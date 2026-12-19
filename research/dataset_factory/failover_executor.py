#!/usr/bin/env python3
"""Deterministic failover execution state machine.

Consumes scripted attempt outcomes so retry/handoff/provenance semantics can be
verified independently of any HTTP transport. A transport adapter can later
produce the same attempt records.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

RETRYABLE={"timeout","transport_error"}

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--request",required=True)
    ap.add_argument("--pool",required=True)
    ap.add_argument("--attempts",required=True)
    ap.add_argument("--max-retries",type=int,default=2)
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    req=load(a.request); pool=load(a.pool)["backends"]
    scripted=load(a.attempts)["attempts"]
    preferred=req.get("backend")
    if preferred not in pool: raise SystemExit("routed backend is not in configured pool")
    order=pool[pool.index(preferred):]+pool[:pool.index(preferred)]
    events=[]; segments=[]; cursor=0; completed=False
    for si,bid in enumerate(order):
        seg={"segment":si,"backend_id":bid,"start_attempt":cursor,"end_attempt":cursor,"termination":None}
        retries=0
        while cursor<len(scripted):
            at=scripted[cursor]
            if at.get("backend_id")!=bid:
                break
            outcome=at["outcome"]
            events.append({"backend_id":bid,"request_id":req["request_id"],"attempt_index":cursor,
              "outcome":outcome,"latency_ms":at.get("latency_ms"),"retry_count":retries,
              "structured_output_ok":at.get("structured_output_ok")})
            cursor+=1; seg["end_attempt"]=cursor
            if outcome=="success":
                seg["termination"]="completed"; completed=True; break
            retryable=outcome in RETRYABLE or (outcome=="http_error" and at.get("retryable") is True)
            if retryable and retries<a.max_retries:
                retries+=1; continue
            seg["termination"]="handoff"
            events.append({"backend_id":bid,"request_id":req["request_id"],"attempt_index":cursor,
              "outcome":"handoff","retry_count":retries,"handoff_to":order[si+1] if si+1<len(order) else None})
            break
        if seg["termination"] is None:
            seg["termination"]="handoff"
        segments.append(seg)
        if completed: break
    result={"request_id":req["request_id"],"completed":completed,
      "selected_backend":segments[-1]["backend_id"] if completed else None,
      "segments":segments,"events":events,"unused_scripted_attempts":len(scripted)-cursor}
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    raise SystemExit(0 if completed else 4)
if __name__=="__main__": main()
