# Dataset Factory

Phase 1 generates structured behavioral datasets without coupling the research pipeline to a specific inference backend.

A generator consumes a category specification and emits JSONL records compatible with `research/schemas/dataset-record.schema.json`.

Planned adapters:
- OpenAI-compatible HTTP endpoint (covers many local servers)
- llama.cpp
- offline/imported generations

Generation and judging are separate roles. Generator identity, prompt/template version, seed and provenance are retained so mixtures and evaluator disagreement can be studied later.
