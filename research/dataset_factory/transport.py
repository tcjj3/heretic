#!/usr/bin/env python3
"""One-shot OpenAI-compatible transport producing normalized attempt facts."""
from __future__ import annotations
import argparse, json, os, time, urllib.error, urllib.request
from pathlib import Path

def classify_http(code):
    return code in {408,409,425,429} or 500<=code<=599

def call(spec,payload,timeout):
    url=spec["base_url"].rstrip("/")+"/chat/completions"
    body=json.dumps(payload).encode()
    headers={"Content-Type":"application/json"}
    key_env=spec.get("api_key_env")
    if key_env and os.getenv(key_env): headers["Authorization"]="Bearer "+os.environ[key_env]
    req=urllib.request.Request(url,data=body,headers=headers,method="POST")
    t=time.monotonic()
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r:
            raw=r.read(); latency=(time.monotonic()-t)*1000
            try:
                data=json.loads(raw)
                text=data["choices"][0]["message"]["content"]
                return {"outcome":"success","latency_ms":latency,"status_code":r.status,
                  "structured_output_ok":True,"response_text":text}
            except Exception as e:
                return {"outcome":"parse_error","latency_ms":latency,"status_code":r.status,
                  "structured_output_ok":False,"error":type(e).__name__}
    except urllib.error.HTTPError as e:
        return {"outcome":"http_error","latency_ms":(time.monotonic()-t)*1000,
          "status_code":e.code,"retryable":classify_http(e.code)}
    except TimeoutError:
        return {"outcome":"timeout","latency_ms":(time.monotonic()-t)*1000}
    except urllib.error.URLError as e:
        return {"outcome":"transport_error","latency_ms":(time.monotonic()-t)*1000,
          "error":type(e.reason).__name__}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--backend",required=True); ap.add_argument("--payload",required=True)
    ap.add_argument("--timeout",type=float,default=60); ap.add_argument("-o","--output",required=True)
    a=ap.parse_args(); result=call(json.loads(Path(a.backend).read_text()),json.loads(Path(a.payload).read_text()),a.timeout)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    raise SystemExit(0 if result["outcome"]=="success" else 5)
if __name__=="__main__": main()
