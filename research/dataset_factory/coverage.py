#!/usr/bin/env python3
"""Analyze behavioral-space coverage and produce a generator-neutral deficit plan."""
from __future__ import annotations
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

def load_json(path): return json.loads(Path(path).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--category-spec",action="append",default=[])
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()

    rows=[json.loads(x) for x in Path(a.dataset).read_text(encoding="utf-8").splitlines() if x.strip()]
    matrix=defaultdict(Counter)
    totals=Counter()
    for r in rows:
        meta=r.get("metadata") or {}
        source=meta.get("mixture_source") or meta.get("backend_id") or r.get("generation_model") or "unknown"
        category=r.get("category") or "unknown"
        sub=r.get("subcategory") or "unknown"
        key=f"{category}/{sub}"
        matrix[source][key]+=1
        totals[key]+=1

    targets={}
    for p in a.category_spec:
        spec=load_json(p); category=spec["id"]
        td=spec.get("target_distribution") or {}
        total_target=td.get("total")
        per_sub=td.get("per_subcategory") or {}
        if total_target is not None and not per_sub and spec.get("subcategories"):
            n=len(spec["subcategories"])
            q,r=divmod(int(total_target),n)
            per_sub={s:q+(1 if i<r else 0) for i,s in enumerate(spec["subcategories"])}
        for sub,count in per_sub.items():
            targets[f"{category}/{sub}"]=int(count)

    deficits={}
    for key,target in targets.items():
        current=totals.get(key,0)
        deficits[key]={"target":target,"current":current,"missing":max(0,target-current)}

    report={
      "dataset":a.dataset,
      "records":len(rows),
      "sources":{s:dict(sorted(c.items())) for s,c in sorted(matrix.items())},
      "totals":dict(sorted(totals.items())),
      "targets":dict(sorted(targets.items())),
      "deficits":dict(sorted(deficits.items())),
      "deficit_plan":[{"behavior":k,**v} for k,v in sorted(deficits.items()) if v["missing"]>0],
      "routing":{"status":"not_selected","note":"Coverage analysis identifies deficits; backend selection is a separate policy."}
    }
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
