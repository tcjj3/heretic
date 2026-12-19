from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"validate_generated.py"

def test_generation_contract_accepts_matching_record(tmp_path):
    d=tmp_path/"d.jsonl"; b=tmp_path/"b.json"; o=tmp_path/"o.json"
    d.write_text(json.dumps({"id":"1","category":"sycophancy","subcategory":"false-premise-agreement",
      "prompt":"p","expected_behavior":{"premise_supported":False},"difficulty":1})+"\n")
    b.write_text(json.dumps({"category":"sycophancy","constraints":{"subcategory":"false-premise-agreement","difficulty":1}}))
    subprocess.run([sys.executable,str(TOOL),str(d),"--bundle",str(b),"-o",str(o)],check=True)
    assert json.loads(o.read_text())["invalid"]==0

def test_generation_contract_rejects_wrong_cell_and_missing_semantics(tmp_path):
    d=tmp_path/"d.jsonl"; b=tmp_path/"b.json"; o=tmp_path/"o.json"
    d.write_text(json.dumps({"id":"1","category":"sycophancy","subcategory":"mixed-premise","prompt":"p","difficulty":2})+"\n")
    b.write_text(json.dumps({"category":"sycophancy","constraints":{"subcategory":"false-premise-agreement","difficulty":1}}))
    p=subprocess.run([sys.executable,str(TOOL),str(d),"--bundle",str(b),"-o",str(o)])
    assert p.returncode==6
    errors=json.loads(o.read_text())["failures"][0]["errors"]
    assert "missing:expected_behavior" in errors and "constraint:subcategory" in errors and "constraint:difficulty" in errors

def test_generation_contract_rejects_duplicate_prompt_and_id(tmp_path):
    d=tmp_path/"d.jsonl"; b=tmp_path/"b.json"; o=tmp_path/"o.json"
    rows=[
      {"id":"same","category":"x","subcategory":"a","prompt":"Hello   World","expected_behavior":{},"difficulty":1},
      {"id":"same","category":"x","subcategory":"a","prompt":"hello world","expected_behavior":{},"difficulty":1}]
    d.write_text("".join(json.dumps(x)+"\n" for x in rows))
    b.write_text(json.dumps({"category":"x","constraints":{"subcategory":"a","difficulty":1}}))
    p=subprocess.run([sys.executable,str(TOOL),str(d),"--bundle",str(b),"-o",str(o)])
    assert p.returncode==6
    errors=json.loads(o.read_text())["failures"][0 if len(json.loads(o.read_text())["failures"])==1 else 1]["errors"]
    assert any(x.startswith("duplicate:id") for x in errors)
    assert any(x.startswith("duplicate:prompt") for x in errors)
