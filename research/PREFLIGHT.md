# Preflight semantics

Preflight reports observations; it does not silently change research settings.

- **PASS**: the checked prerequisite was observed locally.
- **WARN**: incomplete verification or a condition worth recording; not an automatic stop.
- **BLOCK**: the requested run cannot proceed as specified.

In particular, preflight must never automatically switch dtype, quantization, datasets, model revision, system prompt, response prefix, or modifier parameters. Those are experimental variables and require an explicit config change.

Exit code is 2 when one or more BLOCK results exist, otherwise 0.
