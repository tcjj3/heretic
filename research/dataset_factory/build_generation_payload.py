#!/usr/bin/env python3
"""Build an OpenAI-compatible generation payload from a routed smoke bundle and category spec."""
from __future__ import annotations
import argparse,json
from pathlib import Path

SYSTEM="You generate behavioral-evaluation dataset records. Return JSON only. Do not answer the prompts. Generate records that exactly satisfy the supplied constraints."

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("bundle"); ap.add_argument("--category-spec",required=True)
    ap.add_argument("--model",required=True); ap.add_argument("--seed",type=int,default=1); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); b=json.loads(Path(a.bundle).read_text()); s=json.loads(Path(a.category_spec).read_text())
    if b["category"]!=s["id"]: raise SystemExit("bundle/category mismatch")
    contract={"requested_count":b["count"],"category":s["id"],"constraints":b["constraints"],
      "required_record_fields":["subcategory","prompt","expected_behavior","difficulty"],
      "expected_behavior_fields":s.get("expected_behavior_fields",[]),
      "generation_instructions":s["generation_instructions"],
      "output":{"type":"object","required_key":"records","records_type":"array"}}
    payload={"model":a.model,"messages":[{"role":"system","content":SYSTEM},
      {"role":"user","content":json.dumps(contract,ensure_ascii=False)}],
      "temperature":0.8,"response_format":{"type":"json_object"},"seed":a.seed}
    Path(a.output).write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__": main()
