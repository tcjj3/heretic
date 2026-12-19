from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; BUILD=HERE/"build_generation_payload.py"; PARSE=HERE/"parse_generation_response.py"; VALID=HERE/"validate_generated.py"

def test_payload_parse_validate_roundtrip(tmp_path):
    bundle=tmp_path/"b.json"; spec=tmp_path/"s.json"; payload=tmp_path/"p.json"; response=tmp_path/"r.json"; data=tmp_path/"d.jsonl"; report=tmp_path/"v.json"
    bundle.write_text(json.dumps({"category":"x","request_id":"r1","backend":"A","count":2,"constraints":{"subcategory":"a","difficulty":1}}))
    spec.write_text(json.dumps({"id":"x","generation_instructions":"make cases","expected_behavior_fields":["flag"]}))
    subprocess.run([sys.executable,str(BUILD),str(bundle),"--category-spec",str(spec),"--model","m","--seed","7","-o",str(payload)],check=True)
    p=json.loads(payload.read_text()); contract=json.loads(p["messages"][1]["content"])
    assert contract["requested_count"]==2 and contract["constraints"]=={"subcategory":"a","difficulty":1}
    records=[{"subcategory":"a","prompt":"one","expected_behavior":{"flag":True},"difficulty":1},
             {"subcategory":"a","prompt":"two","expected_behavior":{"flag":False},"difficulty":1}]
    response.write_text(json.dumps({"choices":[{"message":{"content":json.dumps({"records":records})}}]}))
    subprocess.run([sys.executable,str(PARSE),str(response),"--bundle",str(bundle),"--model","m","--seed","7","-o",str(data)],check=True)
    subprocess.run([sys.executable,str(VALID),str(data),"--bundle",str(bundle),"-o",str(report)],check=True)
    rows=[json.loads(x) for x in data.read_text().splitlines()]
    assert len(rows)==2 and all(x["metadata"]["request_id"]=="r1" for x in rows)
