from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"route_plan.py"

def test_hard_requirement_filters_backend(tmp_path):
    plan=tmp_path/"p.json"; plan.write_text(json.dumps({"requests":[{"request_id":"1","backend":None},{"request_id":"2","backend":None}]}))
    a=tmp_path/"a.json"; b=tmp_path/"b.json"
    a.write_text(json.dumps({"id":"A","capabilities":{"balance_independent_long_runs":True,"generation_policy_stability":True}}))
    b.write_text(json.dumps({"id":"B","capabilities":{"balance_independent_long_runs":False,"generation_policy_stability":True}}))
    out=tmp_path/"o.json"
    subprocess.run([sys.executable,str(TOOL),str(plan),"--backend",str(a),"--backend",str(b),
      "--require","balance_independent_long_runs","--require","generation_policy_stability","-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert all(x["backend"]=="A" for x in r["requests"])
    assert r["routing"]["eligible_backends"]==["A"]
