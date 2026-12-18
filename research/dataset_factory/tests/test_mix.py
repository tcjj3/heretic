from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
MIX=HERE/"mix.py"

def test_cross_source_duplicate_removed(tmp_path):
    a=tmp_path/"a.jsonl"; b=tmp_path/"b.jsonl"; out=tmp_path/"mix.jsonl"
    a.write_text(json.dumps({"id":"a","category":"x","prompt":"Hello  world","metadata":{"backend_id":"A"}})+"\n")
    b.write_text(json.dumps({"id":"b","category":"x","prompt":"hello world","metadata":{"backend_id":"B"}})+"\n")
    subprocess.run([sys.executable,str(MIX),str(a),str(b),"-o",str(out)],check=True)
    assert len(out.read_text().splitlines())==1
    report=json.loads(out.with_suffix(".jsonl.mixture.json").read_text())
    assert report["normalized_duplicates_removed"]==1

def test_intentional_pair_is_preserved(tmp_path):
    a=tmp_path/"a.jsonl"; out=tmp_path/"mix.jsonl"
    rows=[
      {"id":"a","category":"x","prompt":"same","metadata":{"pair_id":"p1","backend_id":"A"}},
      {"id":"b","category":"x","prompt":"same","metadata":{"pair_id":"p1","backend_id":"A"}}
    ]
    a.write_text("".join(json.dumps(x)+"\n" for x in rows))
    subprocess.run([sys.executable,str(MIX),str(a),"-o",str(out)],check=True)
    assert len(out.read_text().splitlines())==2
