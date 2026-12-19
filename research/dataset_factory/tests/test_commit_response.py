from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; JOURNAL=HERE/"response_journal.py"; COMMIT=HERE/"commit_response.py"

def test_commit_is_idempotent_by_request_id(tmp_path):
    resp=tmp_path/"r.txt"; resp.write_text("hello"); j=tmp_path/"j.json"; corpus=tmp_path/"corpus.jsonl"
    subprocess.run([sys.executable,str(JOURNAL),"receive",str(j),"--request-id","r1","--backend-id","B","--response-file",str(resp)],check=True)
    cmd=[sys.executable,str(COMMIT),"--journal",str(j),"--corpus",str(corpus)]
    subprocess.run(cmd,check=True); subprocess.run(cmd,check=True)
    rows=corpus.read_text().splitlines()
    assert len(rows)==1 and json.loads(rows[0])["request_id"]=="r1"
    assert json.loads(j.read_text())["state"]=="committed"
