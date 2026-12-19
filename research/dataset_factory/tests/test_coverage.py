from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
COVERAGE=HERE/"coverage.py"

def test_deficit_plan_is_generator_neutral(tmp_path):
    ds=tmp_path/"d.jsonl"
    rows=[
      {"category":"x","subcategory":"a","prompt":"1","metadata":{"backend_id":"A"}},
      {"category":"x","subcategory":"a","prompt":"2","metadata":{"backend_id":"B"}},
      {"category":"x","subcategory":"b","prompt":"3","metadata":{"backend_id":"A"}},
    ]
    ds.write_text("".join(json.dumps(x)+"\n" for x in rows))
    spec=tmp_path/"x.json"
    spec.write_text(json.dumps({"id":"x","subcategories":["a","b"],"target_distribution":{"per_subcategory":{"a":3,"b":2}}}))
    out=tmp_path/"coverage.json"
    subprocess.run([sys.executable,str(COVERAGE),str(ds),"--category-spec",str(spec),"-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert r["sources"]["A"]["x/a"]==1
    assert r["sources"]["B"]["x/a"]==1
    assert r["deficits"]["x/a"]["missing"]==1
    assert r["deficits"]["x/b"]["missing"]==1
    assert r["routing"]["status"]=="not_selected"

def test_even_target_distribution(tmp_path):
    ds=tmp_path/"d.jsonl"; ds.write_text("")
    spec=tmp_path/"x.json"
    spec.write_text(json.dumps({"id":"x","subcategories":["a","b","c"],"target_distribution":{"total":5}}))
    out=tmp_path/"coverage.json"
    subprocess.run([sys.executable,str(COVERAGE),str(ds),"--category-spec",str(spec),"-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert sum(r["targets"].values())==5
    assert sorted(r["targets"].values())==[1,2,2]
