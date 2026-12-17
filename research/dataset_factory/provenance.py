"""Shared provenance helpers for Dataset Factory."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

def sha256_bytes(b: bytes)->str: return hashlib.sha256(b).hexdigest()
def sha256_file(path)->str: return sha256_bytes(Path(path).read_bytes())
def sha256_json(obj)->str:
    return sha256_bytes(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())
def load_json(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def atomic_json(path,obj):
    p=Path(path); tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(p)
