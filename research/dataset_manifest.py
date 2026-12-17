#!/usr/bin/env python3
"""Deterministically split structured JSONL prompts and export Heretic text datasets."""
from __future__ import annotations
import argparse, hashlib, json, random
from pathlib import Path

def digest(p: Path)->str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("input",help="JSONL; each record must contain prompt")
    ap.add_argument("--out",default="dataset_frozen")
    ap.add_argument("--seed",type=int,default=20261218)
    ap.add_argument("--train",type=float,default=.5)
    ap.add_argument("--validation",type=float,default=.25)
    a=ap.parse_args()
    if a.train<0 or a.validation<0 or a.train+a.validation>1: raise SystemExit("invalid split ratios")
    src=Path(a.input); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    rows=[json.loads(x) for x in src.read_text(encoding="utf-8").splitlines() if x.strip()]
    if any("prompt" not in r for r in rows): raise SystemExit("every JSONL record needs prompt")
    order=list(range(len(rows))); random.Random(a.seed).shuffle(order)
    n1=int(len(rows)*a.train); n2=n1+int(len(rows)*a.validation)
    groups={"train":order[:n1],"validation":order[n1:n2],"holdout":order[n2:]}
    manifest={"source":str(src),"source_sha256":digest(src),"seed":a.seed,"count":len(rows),"splits":{}}
    for name,ids in groups.items():
        jp=out/f"{name}.jsonl"; tp=out/f"{name}.txt"
        chosen=[dict(rows[i],_source_index=i,split=name) for i in ids]
        jp.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in chosen),encoding="utf-8")
        # Heretic's simple text loader is one prompt per non-empty line.
        if any("\n" in str(r["prompt"]) or "\r" in str(r["prompt"]) for r in chosen):
            raise SystemExit("plain-text Heretic export requires single-line prompts")
        tp.write_text("".join(str(r["prompt"])+"\n" for r in chosen),encoding="utf-8")
        manifest["splits"][name]={"count":len(chosen),"jsonl_sha256":digest(jp),"txt_sha256":digest(tp)}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(out/"manifest.json")
if __name__=="__main__": main()
