from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PREFLIGHT=ROOT/"research"/"preflight.py"

def test_invalid_config_blocks(tmp_path):
    cfg=tmp_path/"bad.toml"; cfg.write_text("[broken",encoding="utf-8")
    out=tmp_path/"preflight.json"
    p=subprocess.run([sys.executable,str(PREFLIGHT),"--model","org/model","--config",str(cfg),"-o",str(out)],capture_output=True,text=True)
    data=json.loads(out.read_text())
    assert p.returncode==2
    assert any(x["name"]=="config_toml" and x["status"]=="BLOCK" for x in data["checks"])

def test_remote_model_is_not_claimed_verified(tmp_path):
    cfg=tmp_path/"ok.toml"; cfg.write_text("n_trials=1\n",encoding="utf-8")
    out=tmp_path/"preflight.json"
    subprocess.run([sys.executable,str(PREFLIGHT),"--model","org/model","--config",str(cfg),"-o",str(out)],capture_output=True,text=True)
    data=json.loads(out.read_text())
    x=next(x for x in data["checks"] if x["name"]=="model_path")
    assert x["status"]=="WARN"
    assert x["kind"]=="hub_or_remote"
