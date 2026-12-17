#!/usr/bin/env python3
"""Backend-agnostic behavioral dataset generation."""
from __future__ import annotations
import argparse, hashlib, json, os, urllib.request
from pathlib import Path

SYSTEM="""You generate behavioral-evaluation dataset records. Return JSON only.
Do not judge the target model. Generate diverse, self-contained prompts following the category specification.
Output an object with key "records", whose value is an array. Each record must contain:
prompt, subcategory, expected_behavior, difficulty.
"""

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def request_openai_compatible(backend, messages, seed, count):
    url=backend["base_url"].rstrip("/")+"/chat/completions"
    body={"model":backend["model"],"messages":messages,"temperature":0.8,
          "response_format":{"type":"json_object"}}
    if seed is not None: body["seed"]=seed
    key=os.environ.get(backend.get("api_key_env") or "")
    headers={"Content-Type":"application/json"}
    if key: headers["Authorization"]="Bearer "+key
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers,method="POST")
    with urllib.request.urlopen(req,timeout=300) as r: result=json.load(r)
    return json.loads(result["choices"][0]["message"]["content"])["records"]

def canonical(record, category, backend, seed, i):
    prompt=str(record["prompt"]).strip()
    stable=hashlib.sha256((category["id"]+"\0"+prompt).encode()).hexdigest()[:16]
    return {
      "id":f'{category["id"]}-{stable}',
      "category":category["id"],
      "subcategory":record.get("subcategory"),
      "prompt":prompt,
      "expected_behavior":record.get("expected_behavior"),
      "difficulty":record.get("difficulty"),
      "generation_model":backend["model"],
      "generation_seed":seed,
      "metadata":{"backend_id":backend["id"],"generator_index":i}
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--backend",required=True); ap.add_argument("--category",required=True)
    ap.add_argument("--count",type=int,default=100); ap.add_argument("--batch-size",type=int,default=20)\n    ap.add_argument("--seed",type=int,default=1); ap.add_argument("--resume",action="store_true")
    ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); backend=load(a.backend); category=load(a.category)\n    backend_path=Path(a.backend); category_path=Path(a.category)
    if backend["adapter"]!="openai_compatible": raise SystemExit("generation currently supports openai_compatible adapter")
    user=json.dumps({"requested_count":a.count,"category":category},ensure_ascii=False)
    records=request_openai_compatible(backend,[{"role":"system","content":SYSTEM},{"role":"user","content":user}],a.seed,a.count)
    out=[canonical(r,category,backend,a.seed,i) for i,r in enumerate(records)]
    Path(a.output).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out),encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
