from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"health.py"

def run(tmp_path,profile,policy):
    p=tmp_path/"p.json"; q=tmp_path/"q.json"; o=tmp_path/"o.json"
    p.write_text(json.dumps({"profiles":{"A":profile}})); q.write_text(json.dumps(policy))
    subprocess.run([sys.executable,str(TOOL),str(p),"--policy",str(q),"-o",str(o)],check=True)
    return json.loads(o.read_text())["backends"]["A"]

def test_insufficient_data_is_not_called_unhealthy(tmp_path):
    r=run(tmp_path,{"observations":3,"success_rate":0.0,"outcomes":{"timeout":3},"latency_ms":{"p95":10}},{"min_observations":20})
    assert r["status"]=="insufficient_data"

def test_policy_interprets_same_profile(tmp_path):
    profile={"observations":100,"success_rate":0.97,"outcomes":{"success":97,"timeout":3},"latency_ms":{"p95":100}}
    strict=run(tmp_path,profile,{"min_observations":20,"min_success_rate":0.99,"min_success_rate_unhealthy":0.8})
    loose=run(tmp_path,profile,{"min_observations":20,"min_success_rate":0.95,"min_success_rate_unhealthy":0.8})
    assert strict["status"]=="degraded"
    assert loose["status"]=="healthy"
