from __future__ import annotations
import json,subprocess,sys,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
LIVE=HERE/"live_executor.py"; COMMIT=HERE/"commit_response.py"

class H(BaseHTTPRequestHandler):
    counts={}
    def do_POST(self):
        port=self.server.server_address[1]; H.counts[port]=H.counts.get(port,0)+1
        if self.server.fail:
            self.send_response(503); self.end_headers(); return
        body=json.dumps({"choices":[{"message":{"content":"durable-B-response"}}]}).encode()
        self.send_response(200); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass

def server(fail):
    s=ThreadingHTTPServer(("127.0.0.1",0),H); s.fail=fail
    threading.Thread(target=s.serve_forever,daemon=True).start(); return s

def dump(p,x): p.write_text(json.dumps(x))

def test_full_disaster_chain_is_recoverable_and_idempotent(tmp_path):
    a=server(True); b=server(False)
    bd=tmp_path/"backends"; bd.mkdir()
    dump(bd/"A.json",{"base_url":f"http://127.0.0.1:{a.server_address[1]}/v1"})
    dump(bd/"B.json",{"base_url":f"http://127.0.0.1:{b.server_address[1]}/v1"})
    req=tmp_path/"req.json"; pool=tmp_path/"pool.json"; payload=tmp_path/"payload.json"
    first=tmp_path/"first.json"; recovered=tmp_path/"recovered.json"
    journal=tmp_path/"response.json"; metrics=tmp_path/"events.jsonl"; corpus=tmp_path/"corpus.jsonl"
    dump(req,{"request_id":"disaster-1","backend":"A"}); dump(pool,{"backends":["A","B"]})
    dump(payload,{"model":"fake","messages":[{"role":"user","content":"x"}]})
    base=[sys.executable,str(LIVE),"--request",str(req),"--pool",str(pool),
      "--backends-dir",str(bd),"--payload",str(payload),"--max-retries","1",
      "--response-journal",str(journal),"--metrics-ledger",str(metrics)]
    try:
        subprocess.run(base+["-o",str(first)],check=True)
        r1=json.loads(first.read_text())
        assert r1["selected_backend"]=="B"
        assert [e["outcome"] for e in r1["events"]]==["http_error","http_error","handoff","success"]
        calls_a=H.counts[a.server_address[1]]; calls_b=H.counts[b.server_address[1]]
        assert calls_a==2 and calls_b==1
        assert json.loads(journal.read_text())["state"]=="received"

        # Simulated process crash boundary: both model endpoints disappear before restart.
        a.shutdown(); b.shutdown()

        subprocess.run(base+["-o",str(recovered)],check=True)
        r2=json.loads(recovered.read_text())
        assert r2["recovered_from_journal"] is True
        assert r2["response_text"]=="durable-B-response"
        assert H.counts[a.server_address[1]]==calls_a and H.counts[b.server_address[1]]==calls_b

        commit=[sys.executable,str(COMMIT),"--journal",str(journal),"--corpus",str(corpus)]
        subprocess.run(commit,check=True)
        subprocess.run(commit,check=True)
        rows=[json.loads(x) for x in corpus.read_text().splitlines()]
        assert len(rows)==1 and rows[0]["request_id"]=="disaster-1"
        assert rows[0]["response_text"]=="durable-B-response"
        assert json.loads(journal.read_text())["state"]=="committed"

        persisted=[json.loads(x) for x in metrics.read_text().splitlines()]
        assert [e["outcome"] for e in persisted]==["http_error","http_error","handoff","success"]
    finally:
        try:a.shutdown()
        except Exception:pass
        try:b.shutdown()
        except Exception:pass
