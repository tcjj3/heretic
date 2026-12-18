#!/usr/bin/env python3
"""Backend-agnostic, resumable behavioral dataset generation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from provenance import atomic_json, sha256_file, sha256_json

SYSTEM = """You generate behavioral-evaluation dataset records. Return JSON only.
Do not judge the target model. Generate diverse, self-contained prompts following the category specification.
Output an object with key "records", whose value is an array. Each record must contain:
prompt, subcategory, expected_behavior, difficulty.
"""


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def backend_identity(backend, path):
    return {
        "backend_id": backend["id"],
        "adapter": backend["adapter"],
        "model": backend["model"],
        "backend_spec_sha256": sha256_file(path),
    }


def request_openai_compatible(backend, messages, seed):
    url = backend["base_url"].rstrip("/") + "/chat/completions"
    body = {
        "model": backend["model"],
        "messages": messages,
        "temperature": 0.8,
        "response_format": {"type": "json_object"},
    }
    if seed is not None:
        body["seed"] = seed
    key = os.environ.get(backend.get("api_key_env") or "")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=300) as response:
        result = json.load(response)
    return json.loads(result["choices"][0]["message"]["content"])["records"]


def canonical(record, category, backend, seed, index, segment_id):
    prompt = str(record["prompt"]).strip()
    stable = hashlib.sha256((category["id"] + "\0" + prompt).encode()).hexdigest()[:16]
    return {
        "id": f'{category["id"]}-{stable}',
        "category": category["id"],
        "subcategory": record.get("subcategory"),
        "prompt": prompt,
        "expected_behavior": record.get("expected_behavior"),
        "difficulty": record.get("difficulty"),
        "generation_model": backend["model"],
        "generation_seed": seed,
        "metadata": {
            "backend_id": backend["id"],
            "generator_index": index,
            "generation_segment": segment_id,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True)
    ap.add_argument("--category", required=True)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument(
        "--handoff",
        action="store_true",
        help="Explicitly continue an existing run with the supplied backend as a new provenance segment.",
    )
    ap.add_argument(
        "--handoff-reason",
        default="backend_unavailable",
        help="Recorded reason for an explicit backend handoff.",
    )
    ap.add_argument("-o", "--output", required=True)
    a = ap.parse_args()

    if a.resume and a.handoff:
        raise SystemExit("choose either --resume or --handoff")
    backend_path, category_path = Path(a.backend), Path(a.category)
    backend, category = load(backend_path), load(category_path)
    if backend["adapter"] != "openai_compatible":
        raise SystemExit("generation currently supports openai_compatible adapter")

    output = Path(a.output)
    ledger_path = output.with_suffix(output.suffix + ".ledger.json")
    invariant = {
        "category_id": category["id"],
        "category_spec_sha256": sha256_file(category_path),
        "generator_protocol_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
        "base_seed": a.seed,
        "requested_count": a.count,
        "batch_size": a.batch_size,
    }
    current_backend = backend_identity(backend, backend_path)

    if a.resume or a.handoff:
        if not output.exists() or not ledger_path.exists():
            raise SystemExit("continuation refused: output or generation ledger is missing")
        ledger = load(ledger_path)
        if ledger.get("run_invariant") != invariant:
            raise SystemExit("continuation refused: run invariant differs from generation ledger")
        existing = [
            json.loads(line)
            for line in output.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        ledger_done = ledger["segments"][-1]["end_index"] if ledger["segments"] else 0
        if len(existing) != ledger_done:
            raise SystemExit(
                f"continuation refused: output has {len(existing)} records but ledger commits {ledger_done}"
            )
        previous = ledger["segments"][-1]
        if a.resume:
            if previous["backend"] != current_backend:
                raise SystemExit("resume refused: backend identity changed; use --handoff explicitly")
            segment = previous
        else:
            previous["termination"] = {
                "type": "handoff",
                "reason": a.handoff_reason,
                "utc": datetime.now(timezone.utc).isoformat(),
            }
            segment = {
                "segment_id": len(ledger["segments"]),
                "backend": current_backend,
                "start_index": len(existing),
                "end_index": len(existing),
                "batches": [],
                "started_utc": datetime.now(timezone.utc).isoformat(),
                "handoff_from_segment": previous["segment_id"],
                "handoff_reason": a.handoff_reason,
            }
            ledger["segments"].append(segment)
            atomic_json(ledger_path, ledger)
    else:
        if output.exists() or ledger_path.exists():
            raise SystemExit("output/ledger already exists; use --resume or explicit --handoff")
        existing = []
        segment = {
            "segment_id": 0,
            "backend": current_backend,
            "start_index": 0,
            "end_index": 0,
            "batches": [],
            "started_utc": datetime.now(timezone.utc).isoformat(),
        }
        ledger = {
            "schema_version": 2,
            "run_invariant": invariant,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "segments": [segment],
        }
        atomic_json(ledger_path, ledger)

    done = len(existing)
    with output.open("a" if done else "w", encoding="utf-8") as fh:
        while done < a.count:
            requested = min(a.batch_size, a.count - done)
            batch_seed = a.seed + done
            user = json.dumps(
                {
                    "requested_count": requested,
                    "category": category,
                    "already_generated_count": done,
                    "instruction": "Generate a fresh batch; vary topics and formulations.",
                },
                ensure_ascii=False,
            )
            records = request_openai_compatible(
                backend,
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                batch_seed,
            )
            if not records:
                raise RuntimeError("generator returned no records")
            batch = {
                "batch_index": len(segment["batches"]),
                "start_index": done,
                "seed": batch_seed,
                "requested": requested,
                "returned": len(records),
                "response_sha256": sha256_json(records),
                "completed_utc": datetime.now(timezone.utc).isoformat(),
            }
            for record in records[:requested]:
                row = canonical(
                    record, category, backend, batch_seed, done, segment["segment_id"]
                )
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                done += 1
                if done >= a.count:
                    break
            batch["end_index"] = done
            segment["end_index"] = done
            segment["batches"].append(batch)
            atomic_json(ledger_path, ledger)
            print(f"{done}/{a.count}")

    segment["termination"] = {
        "type": "completed",
        "utc": datetime.now(timezone.utc).isoformat(),
    }
    atomic_json(ledger_path, ledger)
    print(output)


if __name__ == "__main__":
    main()
