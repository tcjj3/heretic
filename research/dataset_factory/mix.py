#!/usr/bin/env python3
"""Build source-aware mixtures and coverage reports from generated/imported JSONL."""
from __future__ import annotations
import argparse, hashlib, json, re, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

def norm(s):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",s).strip().lower())

def source_of(r, fallback):
    m=r.get("metadata") or {}
    return m.get("backend_id") or r.get("generation_model") or fallback

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("inputs",nargs="+")
    ap.add_argument("-o","--output",required=True)
    ap.add_argument("--keep-normalized-duplicates",action="store_true")
    a=ap.parse_args()
    seen={}; kept=[]; duplicates=[]; coverage=defaultdict(Counter)
    for src_name in a.inputs:
        src=Path(src_name)
        for line_no,line in enumerate(src.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            r=json.loads(line); prompt=str(r["prompt"]).strip()
            source=source_of(r,src.name)
            pair_id=(r.get("metadata") or {}).get("pair_id")
            key=hashlib.sha256(norm(prompt).encode()).hexdigest()
            if key in seen and not pair_id and not a.keep_normalized_duplicates:
                duplicates.append({"source":source,"line":line_no,"duplicate_of":seen[key]})
                continue
            seen.setdefault(key,r.get("id"))
            r["prompt"]=prompt
            meta=dict(r.get("metadata") or {})
            meta["mixture_source"]=source; r["metadata"]=meta
            kept.append(r)
            coverage[source][r.get("category") or "unknown"]+=1
            coverage[source][f"subcategory:{r.get('subcategory') or 'unknown'}"]+=1
    out=Path(a.output)
    out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in kept),encoding="utf-8")
    report={
      "inputs":a.inputs,"kept":len(kept),"normalized_duplicates_removed":len(duplicates),
      "duplicates":duplicates,
      "coverage":{source:dict(counts) for source,counts in coverage.items()},
      "semantic_near_duplicates":{"status":"not_evaluated","policy":"mark-only when implemented"}
    }
    out.with_suffix(out.suffix+".mixture.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(out)
if __name__=="__main__": main()
