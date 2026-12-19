from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"metrics.py"

def test_observations_aggregate_without_health_judgment(tmp_path):
    ledger=tmp_path/"events.jsonl"
    for rid,outcome,lat,ok in [("1","success","100","true"),("2","timeout","500","false"),("3","success","200","true")]:
        subprocess.run([sys.executable,str(TOOL),"append",str(ledger),"--backend-id","A","--request-id",rid,
          "--outcome",outcome,"--latency-ms",lat,"--structured-output-ok",ok],check=True)
    out=tmp_path/"profile.json"
    subprocess.run([sys.executable,str(TOOL),"aggregate",str(ledger),"-o",str(out)],check=True)
    p=json.loads(out.read_text())["profiles"]["A"]
    assert p["observations"]==3
    assert p["outcomes"]["success"]==2 and p["outcomes"]["timeout"]==1
    assert abs(p["success_rate"]-2/3)<1e-9
    assert p["structured_output_rate"]==2/3
    assert "health" not in p
