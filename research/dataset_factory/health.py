#!/usr/bin/env python3
"""Interpret observed backend profiles using an explicit, replaceable policy."""
from __future__ import annotations
import argparse, json
from pathlib import Path

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def evaluate(profile, policy):
    n=profile.get("observations",0); reasons=[]
    minimum=int(policy.get("min_observations",1))
    if n<minimum:
        return {"status":"insufficient_data","reasons":[f"observations {n} < required {minimum}"]}
    hard=False; degraded=False
    sr=profile.get("success_rate")
    if sr is not None:
        if sr<float(policy.get("min_success_rate_unhealthy",0)): hard=True; reasons.append("success_rate below unhealthy threshold")
        elif sr<float(policy.get("min_success_rate",0)): degraded=True; reasons.append("success_rate below preferred threshold")
    p95=(profile.get("latency_ms") or {}).get("p95")
    maxp=policy.get("max_p95_latency_ms")
    if maxp is not None and p95 is not None and p95>float(maxp):
        degraded=True; reasons.append("p95 latency above preferred threshold")
    outcomes=profile.get("outcomes") or {}
    for name,limit in (policy.get("max_outcome_rates") or {}).items():
        rate=outcomes.get(name,0)/n
        if rate>float(limit):
            degraded=True; reasons.append(f"{name} rate {rate:.6f} > {limit}")
    for name,limit in (policy.get("unhealthy_outcome_rates") or {}).items():
        rate=outcomes.get(name,0)/n
        if rate>float(limit):
            hard=True; reasons.append(f"{name} rate {rate:.6f} > unhealthy {limit}")
    return {"status":"unhealthy" if hard else "degraded" if degraded else "healthy","reasons":reasons}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("profile"); ap.add_argument("--policy",required=True); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); data=load(a.profile); policy=load(a.policy)
    result={"policy":policy.get("id","unnamed"),"backends":{}}
    for bid,p in data.get("profiles",{}).items(): result["backends"][bid]=evaluate(p,policy)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
