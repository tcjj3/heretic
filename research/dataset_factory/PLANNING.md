# Coverage-driven generation planning

Coverage analysis and execution routing are separate stages.

1. Coverage tools identify missing or sparse behavioral cells.
2. `plan_generation.py` converts deficits into bounded generation requests.
3. A later routing layer assigns requests to eligible backends.
4. Generation results retain backend/segment/batch provenance and return through the normal mixture and coverage pipeline.

A generation request describes *what evidence is missing*, not *which model must generate it*.
