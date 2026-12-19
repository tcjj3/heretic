#!/usr/bin/env python3
"""Assign planned generation requests to eligible backends using explicit policy."""
from __future__ import annotations
import argparse, json
from pathlib import Path

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("--backend",action="append",required=True)
    ap.add_argument("--require",action="append",default=[])
    ap.add_argument("--prefer",action="append",default=[])
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    plan=load(a.plan); backends=[load(p) for p in a.backend]
    eligible=[]
    for b in backends:
        caps=b.get("capabilities") or {}
        if all(caps.get(k) is True for k in a.require):
            score=sum(1 for k in a.prefer if caps.get(k) is True)
            eligible.append((score,b))
    if not eligible: raise SystemExit("no backend satisfies all hard requirements")
    eligible.sort(key=lambda x:(-x[0],x[1]["id"]))
    for i,r in enumerate(plan["requests"]):
        b=eligible[i%len(eligible)][1]
        r["backend"]=b["id"]; r["status"]="routed"
    plan["routing"]={
      "status":"assigned","hard_requirements":a.require,"preferences":a.prefer,
      "eligible_backends":[b["id"] for _,b in eligible],
      "strategy":"preference-score then deterministic round-robin"
    }
    Path(a.output).write_text(json.dumps(plan,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
