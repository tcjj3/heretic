#!/usr/bin/env python3
"""Import offline/external generations into canonical Dataset Factory JSONL."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from provenance import sha256_file

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("input",help="JSONL records containing at least prompt")
    ap.add_argument("--category",required=True)
    ap.add_argument("--backend-id",required=True)
    ap.add_argument("--model",required=True)
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    src=Path(a.input); out=Path(a.output)
    rows=[]
    for i,line in enumerate(src.read_text(encoding="utf-8").splitlines()):
        if not line.strip(): continue
        r=json.loads(line)
        if "prompt" not in r: raise SystemExit(f"record {i} lacks prompt")
        r.setdefault("id",f"{a.category}-import-{i:06d}")
        r["category"]=a.category
        r.setdefault("generation_model",a.model)
        r.setdefault("generation_seed",None)
        meta=dict(r.get("metadata") or {})
        meta.update({"backend_id":a.backend_id,"imported":True,"source_index":i,
                     "source_sha256":sha256_file(src)})
        r["metadata"]=meta; rows.append(r)
    out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    print(out)
if __name__=="__main__": main()
