#!/usr/bin/env python3
"""Crash-safe response journal: received responses are durable before corpus commit."""
from __future__ import annotations
import argparse,hashlib,json,os,tempfile
from datetime import datetime,timezone
from pathlib import Path

def atomic(path,obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=p.name+".",suffix=".tmp")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,indent=2); f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def receive(path,request_id,backend,response):
    p=Path(path)
    if p.exists(): raise SystemExit("journal already exists")
    atomic(p,{"request_id":request_id,"backend_id":backend,"state":"received",
      "response_sha256":sha(response),"response_text":response,"received_utc":datetime.now(timezone.utc).isoformat()})

def commit(path,artifact):
    p=Path(path); x=json.loads(p.read_text())
    if x["state"]=="committed": return
    if x["state"]!="received": raise SystemExit("invalid journal state")
    x["state"]="committed"; x["artifact"]=str(artifact); x["committed_utc"]=datetime.now(timezone.utc).isoformat(); atomic(p,x)

def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    r=sub.add_parser("receive"); r.add_argument("journal"); r.add_argument("--request-id",required=True); r.add_argument("--backend-id",required=True); r.add_argument("--response-file",required=True)
    c=sub.add_parser("commit"); c.add_argument("journal"); c.add_argument("--artifact",required=True)
    a=ap.parse_args()
    if a.cmd=="receive": receive(a.journal,a.request_id,a.backend_id,Path(a.response_file).read_text())
    else: commit(a.journal,a.artifact)
if __name__=="__main__": main()
