# Heretic Model Behavior Lab

Research instrumentation layered on top of Heretic without modifying `src/heretic/`.

## Phase 0
- `preflight.py`: non-mutating PASS/WARN/BLOCK checks for runtime prerequisites and local weight-footprint evidence.\n- `inspect_model.py`: record model/tokenizer/template/generation metadata.
- `dataset_manifest.py`: turn JSONL prompt records into deterministic train/validation/holdout splits and plain-text files consumable by Heretic.
- `experiment_manifest.py`: freeze hashes and experiment variables before a run.

The design goal is provenance first: every modification experiment should be reproducible and comparable to the untouched upstream baseline.

## Suggested order
1. Inspect the untouched model.
2. Build/freeze datasets.
3. Create an experiment manifest.
4. Run the original Heretic pipeline.
5. Store outputs beside the manifest.

LLM dataset generation and LLM judges belong to later phases; Phase 0 deliberately has no model-dependent evaluator.
