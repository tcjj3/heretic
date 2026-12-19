from __future__ import annotations
import json,subprocess,sys,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]; TOOL=HERE/"backend_preflight.py"
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body=json.dumps({"data":[{"id":"model-x"}]}).encode(); self.send_response(200); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass

def test_preflight_confirms_declared_model(tmp_path):
    s=ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
    try:
        b=tmp_path/"b.json"; o=tmp_path/"o.json"
        b.write_text(json.dumps({"id":"A","adapter":"openai_compatible","model":"model-x","base_url":f"http://127.0.0.1:{s.server_address[1]}/v1","api_key_env":None}))
        subprocess.run([sys.executable,str(TOOL),str(b),"-o",str(o)],check=True)
        assert json.loads(o.read_text())["ready"] is True
    finally:s.shutdown()

def test_preflight_rejects_unlisted_model(tmp_path):
    s=ThreadingHTTPServer(("127.0.0.1",0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
    try:
        b=tmp_path/"b.json"; o=tmp_path/"o.json"
        b.write_text(json.dumps({"id":"A","adapter":"openai_compatible","model":"wrong","base_url":f"http://127.0.0.1:{s.server_address[1]}/v1"}))
        p=subprocess.run([sys.executable,str(TOOL),str(b),"-o",str(o)])
        assert p.returncode==7 and json.loads(o.read_text())["ready"] is False
    finally:s.shutdown()
