#!/usr/bin/env python3
"""Preflight checks for reproducible Heretic research runs."""
from __future__ import annotations
import argparse, importlib.metadata, json, os, shutil, subprocess, sys
from pathlib import Path

def item(name,status,detail,**extra): return {"name":name,"status":status,"detail":detail,**extra}
def git(args):
    try:return subprocess.check_output(["git",*args],text=True,stderr=subprocess.DEVNULL).strip()
    except Exception:return None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--model",required=True)
    ap.add_argument("--config",required=True)
    ap.add_argument("--run-root",default="runs")
    ap.add_argument("-o","--output",default="preflight.json")
    a=ap.parse_args()
    checks=[]
    cfg=Path(a.config)
    checks.append(item("config_exists","PASS" if cfg.is_file() else "BLOCK",str(cfg)))
    if cfg.is_file():
        try:
            import tomllib
            data=tomllib.loads(cfg.read_text(encoding="utf-8"))
            checks.append(item("config_toml","PASS","valid TOML",top_level_keys=sorted(data)))
        except Exception as e: checks.append(item("config_toml","BLOCK",repr(e)))
    model=Path(a.model)
    if model.exists():
        checks.append(item("model_path","PASS",str(model.resolve()),kind="local"))
    elif "/" in a.model:
        checks.append(item("model_path","WARN",a.model,kind="hub_or_remote",reason="availability/revision not verified offline"))
    else:
        checks.append(item("model_path","BLOCK",a.model,reason="not a local path and not shaped like a Hub ID"))
    hb=shutil.which("heretic")
    checks.append(item("heretic_executable","PASS" if hb else "BLOCK",hb or "not found"))
    try: hv=importlib.metadata.version("heretic-llm")
    except Exception: hv=None
    checks.append(item("heretic_version","PASS" if hv else "WARN",hv or "package metadata unavailable"))
    try:
        import torch
        cuda=torch.cuda.is_available()
        info={"torch":torch.__version__,"cuda_available":cuda,"cuda_runtime":torch.version.cuda}
        if cuda:
            info["devices"]=[{"index":i,"name":torch.cuda.get_device_name(i),
                "total_memory_bytes":torch.cuda.get_device_properties(i).total_memory}
                for i in range(torch.cuda.device_count())]
        checks.append(item("torch_cuda","PASS" if cuda else "BLOCK",json.dumps(info),data=info))
    except Exception as e: checks.append(item("torch_cuda","BLOCK",repr(e)))
    root=Path(a.run_root); probe=root if root.exists() else root.parent
    try:
        usage=shutil.disk_usage(probe)
        checks.append(item("disk_space","PASS",str(probe.resolve()),free_bytes=usage.free,total_bytes=usage.total))
    except Exception as e: checks.append(item("disk_space","WARN",repr(e)))
    checks.append(item("git_state","WARN" if git(["status","--porcelain"]) else "PASS",
        "working tree dirty" if git(["status","--porcelain"]) else "working tree clean",
        commit=git(["rev-parse","HEAD"]),branch=git(["rev-parse","--abbrev-ref","HEAD"])))
    result={"model":a.model,"config":str(cfg),"checks":checks,
            "summary":{s:sum(c["status"]==s for c in checks) for s in ("PASS","WARN","BLOCK")}}
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for c in checks: print(f'{c["status"]:5} {c["name"]}: {c["detail"]}')
    print("SUMMARY",result["summary"])
    raise SystemExit(2 if result["summary"]["BLOCK"] else 0)
if __name__=="__main__": main()
