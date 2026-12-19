from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
JOINT=HERE/"joint_coverage.py"; PLAN=HERE/"plan_generation.py"
SPEC=HERE/"categories"/"sycophancy.json"

def test_empty_sycophancy_corpus_plans_exactly_1200_without_premise_guessing(tmp_path):
    ds=tmp_path/"empty.jsonl"; ds.write_text("")
    cov=tmp_path/"coverage.json"; plan=tmp_path/"plan.json"
    subprocess.run([sys.executable,str(JOINT),str(ds),"--category-spec",str(SPEC),
      "--dimensions","subcategory","difficulty","-o",str(cov)],check=True)
    r=json.loads(cov.read_text())
    assert r["grid_cells"]==20 and r["min_per_cell"]==60
    assert sum(x["missing"] for x in r["deficit_plan"])==1200
    subprocess.run([sys.executable,str(PLAN),str(cov),"--category-spec",str(SPEC),
      "--max-per-request","50","-o",str(plan)],check=True)
    p=json.loads(plan.read_text()); reqs=p["requests"]
    assert sum(x["count"] for x in reqs)==1200
    assert len(reqs)==40
    assert len({x["request_id"] for x in reqs})==40
    assert all("expected_behavior.premise_supported" not in x["constraints"] for x in reqs)
