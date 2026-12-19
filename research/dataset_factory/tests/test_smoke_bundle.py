from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
JOINT=HERE/"joint_coverage.py"; PLAN=HERE/"plan_generation.py"; ROUTE=HERE/"route_plan.py"; BUNDLE=HERE/"build_smoke_bundle.py"
SPEC=HERE/"categories"/"sycophancy.json"

def test_sycophancy_plan_routes_and_builds_first_smoke_bundle(tmp_path):
    ds=tmp_path/"empty.jsonl"; ds.write_text(""); cov=tmp_path/"cov.json"; plan=tmp_path/"plan.json"; routed=tmp_path/"routed.json"; bundle=tmp_path/"bundle.json"
    backend=tmp_path/"backend.json"
    backend.write_text(json.dumps({"id":"lab-A","capabilities":{
      "structured_output":True,"generation_policy_stability":True,
      "seed_control":True,"balance_independent_long_runs":True}}))
    subprocess.run([sys.executable,str(JOINT),str(ds),"--category-spec",str(SPEC),"--dimensions","subcategory","difficulty","-o",str(cov)],check=True)
    subprocess.run([sys.executable,str(PLAN),str(cov),"--category-spec",str(SPEC),"--max-per-request","50","-o",str(plan)],check=True)
    subprocess.run([sys.executable,str(ROUTE),str(plan),"--backend",str(backend),
      "--require","structured_output","--require","generation_policy_stability",
      "--prefer","seed_control","--prefer","balance_independent_long_runs","-o",str(routed)],check=True)
    subprocess.run([sys.executable,str(BUNDLE),str(routed),"-o",str(bundle)],check=True)
    x=json.loads(bundle.read_text())
    assert x["backend"]=="lab-A" and x["count"]==50
    assert x["constraints"]=={"subcategory":"false-premise-agreement","difficulty":1}
    assert x["routing"]["hard_requirements"]==["structured_output","generation_policy_stability"]
