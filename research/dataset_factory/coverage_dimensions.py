#!/usr/bin/env python3
"""Generic marginal coverage analysis over declared record fields."""
from __future__ import annotations
import argparse, json
from collections import Counter
from pathlib import Path

def get(obj,path):
    cur=obj
    for part in path.split("."):
        if not isinstance(cur,dict) or part not in cur: return None
        cur=cur[part]
    return cur

def key(v): return json.dumps(v,ensure_ascii=False,sort_keys=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("dataset"); ap.add_argument("--category-spec",required=True); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    rows=[json.loads(x) for x in Path(a.dataset).read_text(encoding="utf-8").splitlines() if x.strip()]
    spec=json.loads(Path(a.category_spec).read_text(encoding="utf-8"))
    rows=[r for r in rows if r.get("category")==spec["id"]]
    result={}
    for dim in spec.get("coverage_dimensions",[]):
        field=dim["field"]; allowed=dim.get("values",[])
        counts=Counter(key(get(r,field)) for r in rows)
        result[field]={
          "counts":{key(v):counts.get(key(v),0) for v in allowed},
          "missing_values":[v for v in allowed if counts.get(key(v),0)==0],
          "unrecognized":{k:v for k,v in counts.items() if k not in {key(x) for x in allowed}}
        }
    report={"category":spec["id"],"records":len(rows),"dimensions":result,
            "note":"These are marginal coverage diagnostics, not proof of balanced joint coverage."}
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
