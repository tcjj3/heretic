#!/usr/bin/env python3
"""Convert coverage deficits into backend-neutral generation requests."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("deficit_report")
    ap.add_argument("--category-spec",required=True)
    ap.add_argument("--max-per-request",type=int,default=50)
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    report=json.loads(Path(a.deficit_report).read_text(encoding="utf-8"))
    spec=json.loads(Path(a.category_spec).read_text(encoding="utf-8"))
    requests=[]
    for cell in report.get("deficit_plan",[]):
        remaining=int(cell["missing"])
        constraints=cell.get("values") or {"behavior":cell.get("behavior")}
        while remaining>0:
            n=min(remaining,a.max_per_request)
            raw=json.dumps({"category":spec["id"],"constraints":constraints,"count":n},sort_keys=True)
            requests.append({
              "request_id":"req-"+hashlib.sha256(raw.encode()).hexdigest()[:16],
              "category":spec["id"],"constraints":constraints,"count":n,
              "status":"planned","backend":None,
              "instruction":"Generate records satisfying these coverage constraints while preserving category requirements."
            })
            remaining-=n
    plan={"category":spec["id"],"source_report":a.deficit_report,
          "requests":requests,
          "routing":{"status":"unassigned","policy":None}}
    Path(a.output).write_text(json.dumps(plan,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
