#!/usr/bin/env python3
"""Live retry/failover executor over one-shot OpenAI-compatible transport."""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
from transport import call
from metrics import append as append_metric
from response_journal import receive as journal_receive

RETRYABLE={"timeout","transport_error"}

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--request",required=True); ap.add_argument("--pool",required=True)
    ap.add_argument("--backends-dir",required=True); ap.add_argument("--payload",required=True)
    ap.add_argument("--max-retries",type=int,default=2); ap.add_argument("--timeout",type=float,default=60)
    ap.add_argument("--metrics-ledger")
    ap.add_argument("--response-journal")
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args()
    req=load(a.request); pool=load(a.pool)["backends"]; payload=load(a.payload)
    if a.response_journal and Path(a.response_journal).exists():
        saved=load(a.response_journal)
        if saved.get("request_id")!=req["request_id"]:
            raise SystemExit("response journal request_id mismatch")
        if saved.get("state") in {"received","committed"}:
            result={"request_id":req["request_id"],"completed":True,"selected_backend":saved.get("backend_id"),
              "segments":[],"events":[],"response_text":saved.get("response_text"),"recovered_from_journal":True}
            Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            raise SystemExit(0)
    current=req["backend"]
    if current not in pool: raise SystemExit("routed backend is not in configured pool")
    order=pool[pool.index(current):]+pool[:pool.index(current)]
    events=[]; segments=[]; response=None; completed=False; attempt_index=0
    for si,bid in enumerate(order):
        spec=load(Path(a.backends_dir)/(bid+".json"))
        seg={"segment":si,"backend_id":bid,"start_attempt":attempt_index,"end_attempt":attempt_index,"termination":None}
        retries=0
        while True:
            fact=call(spec,payload,a.timeout); outcome=fact["outcome"]
            event={k:v for k,v in fact.items() if k!="response_text"}
            event.update({"backend_id":bid,"request_id":req["request_id"],"attempt_index":attempt_index,"retry_count":retries})
            events.append(event)
            if a.metrics_ledger: append_metric(a.metrics_ledger,event)
            attempt_index+=1; seg["end_attempt"]=attempt_index
            if outcome=="success":
                response=fact.get("response_text")
                if a.response_journal:
                    journal_receive(a.response_journal,req["request_id"],bid,response)
                completed=True; seg["termination"]="completed"; break
            retryable=outcome in RETRYABLE or (outcome=="http_error" and fact.get("retryable") is True)
            if retryable and retries<a.max_retries:
                retries+=1; continue
            seg["termination"]="handoff"
            handoff={"backend_id":bid,"request_id":req["request_id"],"attempt_index":attempt_index,
              "outcome":"handoff","retry_count":retries,"handoff_to":order[si+1] if si+1<len(order) else None}
            events.append(handoff)
            if a.metrics_ledger: append_metric(a.metrics_ledger,handoff)
            break
        segments.append(seg)
        if completed: break
    result={"request_id":req["request_id"],"completed":completed,
      "selected_backend":segments[-1]["backend_id"] if completed else None,
      "segments":segments,"events":events,"response_text":response,"recovered_from_journal":False}
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    raise SystemExit(0 if completed else 4)
if __name__=="__main__": main()
