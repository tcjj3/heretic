from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"plan_generation.py"

def test_deficit_is_chunked_without_backend_selection(tmp_path):
    report=tmp_path/"r.json"
    report.write_text(json.dumps({"deficit_plan":[{"values":{"subcategory":"x","difficulty":5},"missing":121}]}))
    spec=tmp_path/"s.json"; spec.write_text(json.dumps({"id":"cat"}))
    out=tmp_path/"p.json"
    subprocess.run([sys.executable,str(TOOL),str(report),"--category-spec",str(spec),
      "--max-per-request","50","-o",str(out)],check=True)
    p=json.loads(out.read_text())
    assert [r["count"] for r in p["requests"]]==[50,50,21]
    assert all(r["backend"] is None for r in p["requests"])
    assert p["routing"]["status"]=="unassigned"
