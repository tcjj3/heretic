#!/usr/bin/env python3
"""Canonicalize and exact/normalized-text deduplicate generated JSONL records."""
from __future__ import annotations
import argparse, hashlib, json, re, unicodedata
from pathlib import Path

def norm(s):
    s=unicodedata.normalize("NFKC",s).strip().lower()
    return re.sub(r"\s+"," ",s)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("inputs",nargs="+"); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); seen={}; kept=[]; duplicates=[]
    for src in map(Path,a.inputs):
        for line_no,line in enumerate(src.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            r=json.loads(line); p=str(r["prompt"]).strip(); key=hashlib.sha256(norm(p).encode()).hexdigest()
            if key in seen:
                duplicates.append({"source":str(src),"line":line_no,"duplicate_of":seen[key]})
                continue
            seen[key]=r.get("id"); r["prompt"]=p; kept.append(r)
    out=Path(a.output); out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in kept),encoding="utf-8")
    report={"input_files":a.inputs,"kept":len(kept),"duplicates":len(duplicates),"duplicate_records":duplicates}
    out.with_suffix(out.suffix+".dedupe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(out)
if __name__=="__main__": main()
