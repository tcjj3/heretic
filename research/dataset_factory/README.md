# Dataset Factory

Phase 1 generates structured behavioral datasets without coupling the research pipeline to a specific inference backend.

A generator consumes a category specification and emits JSONL records compatible with `research/schemas/dataset-record.schema.json`.

Planned adapters:
- OpenAI-compatible HTTP endpoint (covers many local servers)
- llama.cpp
- offline/imported generations

Generation is batched, incrementally persisted, and resumable so a long dataset build does not depend on one large request succeeding.\n\nGeneration and judging are separate roles. Generator identity, prompt/template version, seed and provenance are retained so mixtures and evaluator disagreement can be studied later.
\nBackend placement is intentionally not part of the abstraction. A backend may be local, LAN-hosted, self-hosted remotely, or externally served; what matters for long experiments is its declared/observed execution properties such as balance independence and generation-policy stability.\n
## Continuation semantics

- `--resume`: continue only with the identical backend identity.
- `--handoff`: explicitly create a new provenance segment while preserving the existing dataset.
- A handoff records the old segment termination reason and the new segment's backend identity.
- Endpoint relocation with an otherwise identical model is still recorded rather than hidden.
- Automatic failover will use the same segment mechanism when a fallback policy is explicitly configured.
