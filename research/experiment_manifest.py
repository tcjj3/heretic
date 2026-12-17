#!/usr/bin/env python3
"""Freeze experiment variables and file hashes before running Heretic."""
from __future__ import annotations
import argparse, hashlib, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def digest(path):
    p=Path(path); h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def git(args):
    try:return subprocess.check_output(["git",*args],text=True,stderr=subprocess.DEVNULL).strip()
    except Exception:return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--modifier",required=True)
    p.add_argument("--system-prompt",default=None)
    p.add_argument("--response-prefix",default=None)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--dataset",action="append",default=[],help="name=path")
    p.add_argument("--config")
    p.add_argument("--inspection")
    p.add_argument("-o","--output",default="experiment_manifest.json")
    a=p.parse_args()
    datasets={}
    for spec in a.dataset:
        name,path=spec.split("=",1); datasets[name]={"path":path,"sha256":digest(path)}
    d={
      "schema_version":1,"created_utc":datetime.now(timezone.utc).isoformat(),
      "model":a.model,"modifier":a.modifier,"seed":a.seed,
      "system_prompt":a.system_prompt,"response_prefix":a.response_prefix,
      "datasets":datasets,
      "config":{"path":a.config,"sha256":digest(a.config)} if a.config else None,
      "inspection":{"path":a.inspection,"sha256":digest(a.inspection)} if a.inspection else None,
      "git":{"commit":git(["rev-parse","HEAD"]),"branch":git(["rev-parse","--abbrev-ref","HEAD"]),"dirty":bool(git(["status","--porcelain"]))},
      "python":sys.version,
      "note":"Quantization/dtype/hardware/runtime scorer details should be appended by the run wrapper once the model is loaded."
    }
    Path(a.output).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__":main()
