#!/usr/bin/env python3
"""Non-generating preflight for an OpenAI-compatible dataset generator backend."""
from __future__ import annotations
import argparse,json,os,urllib.request,urllib.error
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("backend"); ap.add_argument("--timeout",type=float,default=10); ap.add_argument("-o","--output",required=True); a=ap.parse_args()
    b=json.loads(Path(a.backend).read_text()); checks=[]; ok=True
    for field in ("id","adapter","model","base_url"):
        good=bool(b.get(field)); checks.append({"check":field,"ok":good})
        ok &= good
    if b.get("adapter")!="openai_compatible": checks.append({"check":"adapter_supported","ok":False}); ok=False
    env=b.get("api_key_env"); key=os.environ.get(env,"") if env else ""
    if env: checks.append({"check":"api_key_env_present","ok":bool(key),"env":env}); ok &= bool(key)
    headers={"Authorization":"Bearer "+key} if key else {}
    if ok:
        url=b["base_url"].rstrip("/")+"/models"
        try:
            req=urllib.request.Request(url,headers=headers); 
            with urllib.request.urlopen(req,timeout=a.timeout) as r:
                body=json.load(r); ids=[x.get("id") for x in body.get("data",[]) if isinstance(x,dict)]
            model_ok=b["model"] in ids if ids else None
            checks.append({"check":"models_endpoint","ok":True,"status":"reachable","declared_model_listed":model_ok})
            if model_ok is False: ok=False
        except Exception as e:
            checks.append({"check":"models_endpoint","ok":False,"error":type(e).__name__}); ok=False
    report={"backend_id":b.get("id"),"ready":bool(ok),"checks":checks}
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    raise SystemExit(0 if ok else 7)
if __name__=="__main__": main()
