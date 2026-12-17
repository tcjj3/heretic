#!/usr/bin/env python3
"""Record model/tokenizer evidence before Heretic modification experiments."""
from __future__ import annotations
import argparse, hashlib, json, platform
from pathlib import Path

def sha256_text(s: str | None) -> str | None:
    return hashlib.sha256(s.encode("utf-8")).hexdigest() if s is not None else None

def main() -> None:
    p=argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("-o","--output",default="model_inspection.json")
    p.add_argument("--trust-remote-code",action="store_true")
    a=p.parse_args()
    from transformers import AutoConfig, AutoTokenizer
    cfg=AutoConfig.from_pretrained(a.model, trust_remote_code=a.trust_remote_code)
    tok=AutoTokenizer.from_pretrained(a.model, trust_remote_code=a.trust_remote_code)
    template=getattr(tok,"chat_template",None)
    special={
        "bos_token":tok.bos_token,"eos_token":tok.eos_token,
        "pad_token":tok.pad_token,"unk_token":tok.unk_token,
        "additional_special_tokens":list(getattr(tok,"additional_special_tokens",[]) or []),
    }
    generation={}
    try:
        from transformers import GenerationConfig
        generation=GenerationConfig.from_pretrained(a.model).to_dict()
    except Exception as e:
        generation={"_load_error":repr(e)}
    data={
        "model":a.model,
        "config":cfg.to_dict(),
        "architecture":getattr(cfg,"architectures",None),
        "model_type":getattr(cfg,"model_type",None),
        "torch_dtype":str(getattr(cfg,"torch_dtype",None)),
        "num_hidden_layers":getattr(cfg,"num_hidden_layers",None),
        "tokenizer_class":tok.__class__.__name__,
        "special_tokens":special,
        "chat_template":template,
        "chat_template_sha256":sha256_text(template),
        "generation_config":generation,
        "environment":{"python":platform.python_version(),"platform":platform.platform()},
        "note":"Static inspection only; load-time module discovery is recorded by the experiment runner later."
    }
    Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+"\n",encoding="utf-8")
    print(a.output)
if __name__=="__main__": main()
