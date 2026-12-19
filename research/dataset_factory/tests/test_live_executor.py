from __future__ import annotations
import json,subprocess,sys,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"live_executor.py"

class Handler(BaseHTTPRequestHandler):
    counts={}
    def do_POST(self):
        port=self.server.server_address[1]; Handler.counts[port]=Handler.counts.get(port,0)+1
        if self.server.fail:
            self.send_response(503); self.end_headers(); self.wfile.write(b"busy"); return
        body=json.dumps({"choices":[{"message":{"content":"from-B"}}]}).encode()
        self.send_response(200); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass

def server(fail):
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler); s.fail=fail
    threading.Thread(target=s.serve_forever,daemon=True).start(); return s

def dump(p,x): p.write_text(json.dumps(x))

def test_live_503_retry_handoff_success(tmp_path):
    a=server(True); b=server(False)
    try:
        bd=tmp_path/"backends"; bd.mkdir()
        dump(bd/"A.json",{"base_url":f"http://127.0.0.1:{a.server_address[1]}/v1"})
        dump(bd/"B.json",{"base_url":f"http://127.0.0.1:{b.server_address[1]}/v1"})
        req=tmp_path/"req.json"; pool=tmp_path/"pool.json"; payload=tmp_path/"payload.json"; out=tmp_path/"out.json"; ledger=tmp_path/"events.jsonl"
        dump(req,{"request_id":"r-live","backend":"A"}); dump(pool,{"backends":["A","B"]})
        dump(payload,{"model":"fake","messages":[{"role":"user","content":"x"}]})
        subprocess.run([sys.executable,str(TOOL),"--request",str(req),"--pool",str(pool),
          "--backends-dir",str(bd),"--payload",str(payload),"--max-retries","1","--metrics-ledger",str(ledger),"-o",str(out)],check=True)
        r=json.loads(out.read_text())
        assert r["completed"] is True and r["selected_backend"]=="B" and r["response_text"]=="from-B"
        assert [e["outcome"] for e in r["events"]]==["http_error","http_error","handoff","success"]
        assert [s["termination"] for s in r["segments"]]==["handoff","completed"]
        assert Handler.counts[a.server_address[1]]==2 and Handler.counts[b.server_address[1]]==1
        persisted=[json.loads(x) for x in ledger.read_text().splitlines()]
        assert [e["outcome"] for e in persisted]==["http_error","http_error","handoff","success"]
    finally:
        a.shutdown(); b.shutdown()
