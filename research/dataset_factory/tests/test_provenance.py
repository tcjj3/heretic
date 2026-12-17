from __future__ import annotations
import json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from provenance import sha256_json, atomic_json

def test_json_hash_is_key_order_independent():
    assert sha256_json({"a":1,"b":2})==sha256_json({"b":2,"a":1})

def test_atomic_json_roundtrip(tmp_path):
    p=tmp_path/"x.json"; atomic_json(p,{"x":"✓"})
    assert json.loads(p.read_text(encoding="utf-8"))=={"x":"✓"}
