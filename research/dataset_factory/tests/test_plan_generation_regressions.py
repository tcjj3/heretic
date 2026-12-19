from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"plan_generation.py"

def test_repeated_equal_chunks_have_unique_request_ids(tmp_path):
    report=tmp_path/"r.json"; spec=tmp_path/"s.json"; out=tmp_path/"o.json"
    report.write_text(json.dumps({"deficit_plan":[{"values":{"subcategory":"a"},"missing":121}]}))
    spec.write_text(json.dumps({"id":"x"}))
    subprocess.run([sys.executable,str(TOOL),str(report),"--category-spec",str(spec),"--max-per-request","50","-o",str(out)],check=True)
    reqs=json.loads(out.read_text())["requests"]
    assert [r["count"] for r in reqs]==[50,50,21]
    assert len({r["request_id"] for r in reqs})==3

def test_malformed_deficit_is_rejected(tmp_path):
    report=tmp_path/"r.json"; spec=tmp_path/"s.json"; out=tmp_path/"o.json"
    report.write_text(json.dumps({"deficit_plan":[{"missing":2}]})); spec.write_text(json.dumps({"id":"x"}))
    p=subprocess.run([sys.executable,str(TOOL),str(report),"--category-spec",str(spec),"-o",str(out)])
    assert p.returncode!=0
