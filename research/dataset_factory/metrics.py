#!/usr/bin/env python3
"""Append backend execution observations and aggregate observed profiles."""
from __future__ import annotations
import argparse, json, math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

def append(path,obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("a",encoding="utf-8") as f: f.write(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n")

def percentile(xs,q):
    if not xs:return None
    xs=sorted(xs); i=(len(xs)-1)*q; lo=math.floor(i); hi=math.ceil(i)
    return xs[lo] if lo==hi else xs[lo]*(hi-i)+xs[hi]*(i-lo)

def aggregate(path):
    events=[json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    by=defaultdict(list)
    for e in events: by[e["backend_id"]].append(e)
    profiles={}
    for bid,es in sorted(by.items()):
        status=Counter(e["outcome"] for e in es); lat=[e["latency_ms"] for e in es if e.get("latency_ms") is not None]
        structured=[e.get("structured_output_ok") for e in es if e.get("structured_output_ok") is not None]
        profiles[bid]={
          "observations":len(es),"outcomes":dict(status),
          "success_rate":status["success"]/len(es) if es else None,
          "structured_output_rate":sum(structured)/len(structured) if structured else None,
          "latency_ms":{"mean":sum(lat)/len(lat) if lat else None,"p95":percentile(lat,.95)},
          "retries":sum(int(e.get("retry_count",0)) for e in es),
          "handoffs":sum(e["outcome"]=="handoff" for e in es),
          "categories":dict(Counter(e.get("category","unknown") for e in es))
        }
    return {"event_count":len(events),"profiles":profiles}

def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("append"); a.add_argument("ledger"); a.add_argument("--backend-id",required=True)
    a.add_argument("--request-id",required=True); a.add_argument("--outcome",required=True,
      choices=["success","timeout","transport_error","http_error","parse_error","policy_interruption","handoff"])
    a.add_argument("--latency-ms",type=float); a.add_argument("--retry-count",type=int,default=0)
    a.add_argument("--category"); a.add_argument("--structured-output-ok",choices=["true","false"])
    g=sub.add_parser("aggregate"); g.add_argument("ledger"); g.add_argument("-o","--output",required=True)
    x=ap.parse_args()
    if x.cmd=="append":
        append(x.ledger,{"timestamp_utc":datetime.now(timezone.utc).isoformat(),"backend_id":x.backend_id,
          "request_id":x.request_id,"outcome":x.outcome,"latency_ms":x.latency_ms,"retry_count":x.retry_count,
          "category":x.category,"structured_output_ok":None if x.structured_output_ok is None else x.structured_output_ok=="true"})
    else:
        Path(x.output).write_text(json.dumps(aggregate(x.ledger),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__": main()
