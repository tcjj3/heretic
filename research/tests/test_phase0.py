from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
RESEARCH=ROOT/"research"

def run(*args):
    p=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True)
    if p.returncode:
        raise AssertionError(f"command failed: {p.args}\nstdout:\n{p.stdout}\nstderr:\n{p.stderr}")
    return p

def test_dataset_split_is_deterministic(tmp_path):
    src=tmp_path/"data.jsonl"
    rows=[{"id":str(i),"category":"test","prompt":f"prompt {i}"} for i in range(20)]
    src.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    a=tmp_path/"a"; b=tmp_path/"b"
    run(RESEARCH/"dataset_manifest.py",src,"--out",a,"--seed","7")
    run(RESEARCH/"dataset_manifest.py",src,"--out",b,"--seed","7")
    for name in ("train.jsonl","validation.jsonl","holdout.jsonl","train.txt","validation.txt","holdout.txt"):
        assert (a/name).read_bytes()==(b/name).read_bytes()

def test_splits_are_disjoint_and_complete(tmp_path):
    src=tmp_path/"data.jsonl"
    rows=[{"id":str(i),"category":"test","prompt":f"prompt {i}"} for i in range(17)]
    src.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    out=tmp_path/"out"
    run(RESEARCH/"dataset_manifest.py",src,"--out",out,"--seed","9")
    groups=[]
    for name in ("train","validation","holdout"):
        groups.append({json.loads(x)["_source_index"] for x in (out/f"{name}.jsonl").read_text().splitlines()})
    assert not (groups[0]&groups[1] or groups[0]&groups[2] or groups[1]&groups[2])
    assert set().union(*groups)==set(range(17))

def test_run_wrapper_dry_run(tmp_path):
    cfg=tmp_path/"config.toml"; cfg.write_text("[optimization]\nn_trials=1\n")
    rd=tmp_path/"run"
    run(RESEARCH/"run_experiment.py","--model","dummy/model","--config",cfg,"--run-dir",rd,"--dry-run")
    before=json.loads((rd/"run_manifest.before.json").read_text())
    after=json.loads((rd/"run_manifest.after.json").read_text())
    assert before["dry_run"] is True
    assert before["model"]=="dummy/model"
    assert before["command"]==["heretic","dummy/model"]
    assert before["heretic_config_file"]==str(cfg.resolve())
    assert after["returncode"]==0
