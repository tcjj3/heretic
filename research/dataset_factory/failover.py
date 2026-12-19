#!/usr/bin/env python3
"""Choose an explicit fallback from a configured pool using health results."""
from __future__ import annotations
import argparse, json
from pathlib import Path

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--current",required=True); ap.add_argument("--pool",required=True)
    ap.add_argument("--health",required=True); ap.add_argument("--allow-degraded",action="store_true"); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); pool=load(a.pool); health=load(a.health).get("backends",{})
    ids=pool.get("backends",[])
    if a.current not in ids: raise SystemExit("current backend is not in configured fallback pool")
    accepted={"healthy"}|({"degraded"} if a.allow_degraded else set())
    current_status=(health.get(a.current) or {}).get("status","unknown")
    selected=a.current if current_status in accepted else None
    reason="current_accepted" if selected else "current_not_accepted"
    if selected is None:
        start=ids.index(a.current)
        for bid in ids[start+1:]+ids[:start]:
            if (health.get(bid) or {}).get("status") in accepted:
                selected=bid; reason="fallback_selected"; break
    result={"current":a.current,"current_status":current_status,"selected":selected,"reason":reason,
      "handoff_required":selected is not None and selected!=a.current,
      "pool_id":pool.get("id"),"accepted_health":sorted(accepted)}
    if selected is None: result["reason"]="no_acceptable_backend"
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if selected is None: raise SystemExit(3)
if __name__=="__main__": main()
