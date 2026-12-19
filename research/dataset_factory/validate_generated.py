#!/usr/bin/env python3
"""Validate generated records against generic and request-specific generation contracts."""
from __future__ import annotations
import argparse,json
from pathlib import Path

def get(obj,path):
    cur=obj
    for part in path.split("."):
        if not isinstance(cur,dict) or part not in cur: return None
        cur=cur[part]
    return cur

def validate(row,bundle):
    errors=[]
    for k in ("id","category","prompt","subcategory","expected_behavior","difficulty"):
        if k not in row: errors.append(f"missing:{k}")
    if not isinstance(row.get("id"),str) or not row.get("id","").strip(): errors.append("invalid:id")
    if not isinstance(row.get("prompt"),str) or not row.get("prompt","").strip(): errors.append("invalid:prompt")
    if row.get("category")!=bundle["category"]: errors.append("mismatch:category")
    if not isinstance(row.get("expected_behavior"),dict): errors.append("invalid:expected_behavior")
    if not isinstance(row.get("difficulty"),(int,float)): errors.append("invalid:difficulty")
    for field,value in bundle.get("constraints",{}).items():
        if get(row,field)!=value: errors.append(f"constraint:{field}")
    return errors

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("dataset"); ap.add_argument("--bundle",required=True); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); bundle=json.loads(Path(a.bundle).read_text()); rows=[json.loads(x) for x in Path(a.dataset).read_text().splitlines() if x.strip()]
    failures=[]
    seen_ids={}; seen_prompts={}
    for i,row in enumerate(rows):
        e=validate(row,bundle)
        rid=row.get("id"); prompt=" ".join(str(row.get("prompt","")).split()).casefold()
        if rid in seen_ids: e.append(f"duplicate:id:first={seen_ids[rid]}")
        else: seen_ids[rid]=i
        if prompt and prompt in seen_prompts: e.append(f"duplicate:prompt:first={seen_prompts[prompt]}")
        elif prompt: seen_prompts[prompt]=i
        if e: failures.append({"index":i,"id":rid,"errors":e})
    report={"records":len(rows),"valid":len(rows)-len(failures),"invalid":len(failures),"failures":failures}
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    raise SystemExit(0 if not failures else 6)
if __name__=="__main__": main()
