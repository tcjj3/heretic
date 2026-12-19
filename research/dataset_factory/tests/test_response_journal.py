from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"response_journal.py"

def test_received_state_survives_before_commit(tmp_path):
    resp=tmp_path/"resp.txt"; resp.write_text("payload")
    j=tmp_path/"r1.json"
    subprocess.run([sys.executable,str(TOOL),"receive",str(j),"--request-id","r1","--backend-id","B","--response-file",str(resp)],check=True)
    x=json.loads(j.read_text()); assert x["state"]=="received" and x["response_text"]=="payload"
    subprocess.run([sys.executable,str(TOOL),"commit",str(j),"--artifact","corpus.jsonl"],check=True)
    y=json.loads(j.read_text()); assert y["state"]=="committed" and y["artifact"]=="corpus.jsonl"
    subprocess.run([sys.executable,str(TOOL),"commit",str(j),"--artifact","corpus.jsonl"],check=True)
