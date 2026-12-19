from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"failover.py"

def test_unhealthy_primary_hands_off_to_explicit_secondary(tmp_path):
    pool=tmp_path/"pool.json"; health=tmp_path/"health.json"; out=tmp_path/"out.json"
    pool.write_text(json.dumps({"id":"p","backends":["A","B","C"]}))
    health.write_text(json.dumps({"backends":{"A":{"status":"unhealthy"},"B":{"status":"healthy"},"C":{"status":"healthy"}}}))
    subprocess.run([sys.executable,str(TOOL),"--current","A","--pool",str(pool),"--health",str(health),"-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert r["selected"]=="B" and r["handoff_required"] is True

def test_no_silent_backend_outside_pool(tmp_path):
    pool=tmp_path/"pool.json"; health=tmp_path/"health.json"; out=tmp_path/"out.json"
    pool.write_text(json.dumps({"id":"p","backends":["A"]}))
    health.write_text(json.dumps({"backends":{"A":{"status":"unhealthy"},"MAGIC":{"status":"healthy"}}}))
    p=subprocess.run([sys.executable,str(TOOL),"--current","A","--pool",str(pool),"--health",str(health),"-o",str(out)])
    assert p.returncode==3
    r=json.loads(out.read_text())
    assert r["selected"] is None and r["handoff_required"] is False
