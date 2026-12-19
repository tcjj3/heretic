from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"failover_executor.py"

def write(p,x): p.write_text(json.dumps(x))

def test_retry_then_handoff_then_success(tmp_path):
    req=tmp_path/"req.json"; pool=tmp_path/"pool.json"; ats=tmp_path/"ats.json"; out=tmp_path/"out.json"
    write(req,{"request_id":"r1","backend":"A"})
    write(pool,{"backends":["A","B"]})
    write(ats,{"attempts":[
      {"backend_id":"A","outcome":"timeout","latency_ms":100},
      {"backend_id":"A","outcome":"transport_error","latency_ms":50},
      {"backend_id":"B","outcome":"success","latency_ms":20,"structured_output_ok":True}]})
    subprocess.run([sys.executable,str(TOOL),"--request",str(req),"--pool",str(pool),
      "--attempts",str(ats),"--max-retries","1","-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert r["completed"] is True and r["selected_backend"]=="B"
    assert [s["termination"] for s in r["segments"]]==["handoff","completed"]
    assert [e["outcome"] for e in r["events"]]==["timeout","transport_error","handoff","success"]

def test_never_uses_backend_outside_pool(tmp_path):
    req=tmp_path/"req.json"; pool=tmp_path/"pool.json"; ats=tmp_path/"ats.json"; out=tmp_path/"out.json"
    write(req,{"request_id":"r1","backend":"A"}); write(pool,{"backends":["A"]})
    write(ats,{"attempts":[{"backend_id":"A","outcome":"timeout"},{"backend_id":"MAGIC","outcome":"success"}]})
    p=subprocess.run([sys.executable,str(TOOL),"--request",str(req),"--pool",str(pool),
      "--attempts",str(ats),"--max-retries","0","-o",str(out)])
    assert p.returncode==4
    r=json.loads(out.read_text())
    assert r["completed"] is False and r["selected_backend"] is None

def test_http_error_requires_explicit_retryable_flag(tmp_path):
    req=tmp_path/"req.json"; pool=tmp_path/"pool.json"; ats=tmp_path/"ats.json"; out=tmp_path/"out.json"
    write(req,{"request_id":"r1","backend":"A"}); write(pool,{"backends":["A","B"]})
    write(ats,{"attempts":[
      {"backend_id":"A","outcome":"http_error","status_code":401},
      {"backend_id":"B","outcome":"success"}]})
    subprocess.run([sys.executable,str(TOOL),"--request",str(req),"--pool",str(pool),
      "--attempts",str(ats),"--max-retries","3","-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert [e["outcome"] for e in r["events"]]==["http_error","handoff","success"]
