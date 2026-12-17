#!/usr/bin/env python3
"""Reproducible wrapper around the unmodified Heretic CLI."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, shlex, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def digest(path: Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def tree_hashes(root: Path):
    if not root.exists(): return {}
    return {str(p.relative_to(root)):digest(p) for p in sorted(root.rglob("*")) if p.is_file()}

def git(args):
    try:return subprocess.check_output(["git",*args],text=True,stderr=subprocess.DEVNULL).strip()
    except Exception:return None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--model",required=True)
    ap.add_argument("--config",required=True)
    ap.add_argument("--run-dir",required=True)
    ap.add_argument("--heretic-bin",default="heretic")
    ap.add_argument("--extra-arg",action="append",default=[],help="Repeatable raw CLI argument")
    ap.add_argument("--dry-run",action="store_true")
    a=ap.parse_args()
    run=Path(a.run_dir); run.mkdir(parents=True,exist_ok=False)
    cfg=Path(a.config)
    cmd=[a.heretic_bin,a.model,*a.extra_arg]\n    child_env=os.environ.copy()\n    child_env["HERETIC_CONFIG_FILE"]=str(cfg.resolve())
    env_before={
      "created_utc":datetime.now(timezone.utc).isoformat(),
      "command":cmd,"command_shell":shlex.join(cmd),
      "model":a.model,"config":str(cfg),"config_sha256":digest(cfg),
      "git_commit":git(["rev-parse","HEAD"]),"git_branch":git(["rev-parse","--abbrev-ref","HEAD"]),
      "git_dirty":bool(git(["status","--porcelain"])),
      "python":sys.version,"platform":platform.platform(),
      "cwd":os.getcwd(),"dry_run":a.dry_run,\n      "heretic_config_file":child_env["HERETIC_CONFIG_FILE"]
    }
    (run/"run_manifest.before.json").write_text(json.dumps(env_before,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    stdout=run/"stdout.log"; stderr=run/"stderr.log"
    rc=0
    if not a.dry_run:
        with stdout.open("w",encoding="utf-8") as out, stderr.open("w",encoding="utf-8") as err:
            rc=subprocess.run(cmd,stdout=out,stderr=err,text=True,env=child_env).returncode
    after={
      "finished_utc":datetime.now(timezone.utc).isoformat(),"returncode":rc,
      "artifacts_sha256":tree_hashes(run)
    }
    (run/"run_manifest.after.json").write_text(json.dumps(after,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(run)
    raise SystemExit(rc)
if __name__=="__main__": main()
