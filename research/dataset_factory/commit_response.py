#!/usr/bin/env python3
"""Commit a received response journal to JSONL corpus at most once per request_id."""
from __future__ import annotations
import argparse,json,os
from pathlib import Path
from response_journal import commit as mark_committed

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--journal",required=True); ap.add_argument("--corpus",required=True)
    a=ap.parse_args(); jp=Path(a.journal); cp=Path(a.corpus); j=json.loads(jp.read_text())
    rid=j["request_id"]
    existing=[]
    if cp.exists():
        existing=[json.loads(x) for x in cp.read_text(encoding="utf-8").splitlines() if x.strip()]
    matches=[x for x in existing if x.get("request_id")==rid]
    if len(matches)>1: raise SystemExit("corpus already contains duplicate request_id")
    if not matches:
        cp.parent.mkdir(parents=True,exist_ok=True)
        rec={"request_id":rid,"backend_id":j.get("backend_id"),"response_text":j.get("response_text"),
          "response_sha256":j.get("response_sha256")}
        with cp.open("a",encoding="utf-8") as f:
            f.write(json.dumps(rec,ensure_ascii=False,separators=(",",":"))+"\n"); f.flush(); os.fsync(f.fileno())
    mark_committed(jp,cp)
if __name__=="__main__": main()
