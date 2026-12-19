#!/usr/bin/env python3
"""Joint coverage and sparse-cell diagnostics for declared behavioral dimensions."""
from __future__ import annotations
import argparse, itertools, json
from collections import Counter
from pathlib import Path

def get(obj,path):
    cur=obj
    for part in path.split("."):
        if not isinstance(cur,dict) or part not in cur: return None
        cur=cur[part]
    return cur

def enc(v): return json.dumps(v,ensure_ascii=False,sort_keys=True)

def excluded(values, rules):
    for rule in rules:
        if all(values.get(k)==v for k,v in rule.items()):
            return True
    return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("dataset"); ap.add_argument("--category-spec",required=True)
    ap.add_argument("--dimensions",nargs="+",required=True)
    ap.add_argument("--min-per-cell",type=int,default=1)
    ap.add_argument("--max-cells",type=int,default=10000)
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    spec=json.loads(Path(a.category_spec).read_text(encoding="utf-8"))
    declared={d["field"]:d.get("values",[]) for d in spec.get("coverage_dimensions",[])}
    missing=[d for d in a.dimensions if d not in declared]
    if missing: raise SystemExit("undeclared coverage dimensions: "+", ".join(missing))
    values=[declared[d] for d in a.dimensions]
    raw_count=1
    for v in values: raw_count*=len(v)
    if raw_count>a.max_cells:
        raise SystemExit(f"joint grid has {raw_count} cells before exclusions; exceeds --max-cells={a.max_cells}")
    rules=spec.get("joint_excluded_cells",[])
    rows=[json.loads(x) for x in Path(a.dataset).read_text(encoding="utf-8").splitlines() if x.strip()]
    rows=[r for r in rows if r.get("category")==spec["id"]]
    counts=Counter(tuple(enc(get(r,d)) for d in a.dimensions) for r in rows)
    cells=[]; deficits=[]; excluded_count=0
    for combo in itertools.product(*values):
        cell_values=dict(zip(a.dimensions,combo))
        if excluded(cell_values,rules):
            excluded_count+=1; continue
        k=tuple(enc(v) for v in combo); n=counts.get(k,0)
        cell={"values":cell_values,"count":n}
        cells.append(cell)
        if n<a.min_per_cell:
            deficits.append({**cell,"missing":a.min_per_cell-n})
    report={"category":spec["id"],"dimensions":a.dimensions,"grid_cells":len(cells),"raw_grid_cells":raw_count,"excluded_cells":excluded_count,
            "min_per_cell":a.min_per_cell,"observed_records":len(rows),
            "covered_cells":sum(c["count"]>0 for c in cells),
            "empty_cells":sum(c["count"]==0 for c in cells),
            "cells":cells,"deficit_plan":deficits}
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
