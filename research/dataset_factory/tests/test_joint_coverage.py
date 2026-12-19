from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"joint_coverage.py"

def test_joint_hole_detected_when_marginals_exist(tmp_path):
    ds=tmp_path/"d.jsonl"
    rows=[
      {"category":"x","subcategory":"a","difficulty":1,"prompt":"1"},
      {"category":"x","subcategory":"a","difficulty":2,"prompt":"2"},
      {"category":"x","subcategory":"b","difficulty":1,"prompt":"3"},
    ]
    ds.write_text("".join(json.dumps(x)+"\n" for x in rows))
    spec=tmp_path/"s.json"
    spec.write_text(json.dumps({"id":"x","coverage_dimensions":[
      {"field":"subcategory","values":["a","b"]},{"field":"difficulty","values":[1,2]}]}))
    out=tmp_path/"o.json"
    subprocess.run([sys.executable,str(TOOL),str(ds),"--category-spec",str(spec),
      "--dimensions","subcategory","difficulty","--min-per-cell","1","-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert r["covered_cells"]==3 and r["empty_cells"]==1
    assert r["deficit_plan"]==[{"values":{"subcategory":"b","difficulty":2},"count":0,"missing":1}]

def test_grid_explosion_is_blocked(tmp_path):
    ds=tmp_path/"d.jsonl"; ds.write_text("")
    spec=tmp_path/"s.json"
    spec.write_text(json.dumps({"id":"x","coverage_dimensions":[
      {"field":"a","values":list(range(101))},{"field":"b","values":list(range(101))}]}))
    out=tmp_path/"o.json"
    p=subprocess.run([sys.executable,str(TOOL),str(ds),"--category-spec",str(spec),
      "--dimensions","a","b","--max-cells","10000","-o",str(out)],capture_output=True,text=True)
    assert p.returncode!=0

def test_explicit_impossible_cell_is_not_reported_as_deficit(tmp_path):
    ds=tmp_path/"d.jsonl"
    ds.write_text(json.dumps({"category":"x","subcategory":"a","expected_behavior":{"flag":True}})+"\n")
    spec=tmp_path/"spec.json"
    spec.write_text(json.dumps({"id":"x","coverage_dimensions":[
      {"field":"subcategory","values":["a","b"]},
      {"field":"expected_behavior.flag","values":[True,False]}],
      "joint_excluded_cells":[{"subcategory":"b","expected_behavior.flag":False}]}))
    out=tmp_path/"out.json"
    subprocess.run([sys.executable,str(TOOL),str(ds),"--category-spec",str(spec),
      "--dimensions","subcategory","expected_behavior.flag","--min-per-cell","1","-o",str(out)],check=True)
    r=json.loads(out.read_text())
    assert r["raw_grid_cells"]==4 and r["grid_cells"]==3 and r["excluded_cells"]==1
    assert not any(x["values"]=={"subcategory":"b","expected_behavior.flag":False} for x in r["deficit_plan"])
