#!/usr/bin/env python3
"""Build a backend-neutral first-request smoke bundle from a routed generation plan."""
from __future__ import annotations
import argparse,json
from pathlib import Path

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("routed_plan"); ap.add_argument("--request-index",type=int,default=0)
    ap.add_argument("-o","--output",required=True); a=ap.parse_args()
    plan=load(a.routed_plan); reqs=plan.get("requests",[])
    if not (0<=a.request_index<len(reqs)): raise SystemExit("request index out of range")
    r=reqs[a.request_index]
    if r.get("status")!="routed" or not r.get("backend"): raise SystemExit("request is not routed")
    bundle={"kind":"dataset-generation-smoke","category":r["category"],"request_id":r["request_id"],
      "backend":r["backend"],"count":r["count"],"constraints":r["constraints"],
      "instruction":r["instruction"],"source_request_index":a.request_index,
      "routing":plan.get("routing",{})}
    Path(a.output).write_text(json.dumps(bundle,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
