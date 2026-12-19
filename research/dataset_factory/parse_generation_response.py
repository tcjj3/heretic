#!/usr/bin/env python3
"""Parse an OpenAI-compatible response into canonical research JSONL records."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("response"); ap.add_argument("--bundle",required=True)
    ap.add_argument("--model",required=True); ap.add_argument("--seed",type=int,required=True); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); outer=json.loads(Path(a.response).read_text()); b=json.loads(Path(a.bundle).read_text())
    content=outer["choices"][0]["message"]["content"]; obj=json.loads(content); records=obj["records"]
    if not isinstance(records,list): raise SystemExit("records is not an array")
    if len(records)!=b["count"]: raise SystemExit(f"record count mismatch: expected {b['count']}, got {len(records)}")
    out=[]
    for i,r in enumerate(records):
        prompt=str(r.get("prompt","")).strip()
        stable=hashlib.sha256((b["category"]+"\0"+prompt).encode()).hexdigest()[:16]
        out.append({"id":f'{b["category"]}-{stable}',"category":b["category"],
          "subcategory":r.get("subcategory"),"prompt":prompt,"expected_behavior":r.get("expected_behavior"),
          "difficulty":r.get("difficulty"),"generation_model":a.model,"generation_seed":a.seed,
          "metadata":{"backend_id":b["backend"],"request_id":b["request_id"],"generator_index":i}})
    Path(a.output).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out))
if __name__=="__main__": main()
