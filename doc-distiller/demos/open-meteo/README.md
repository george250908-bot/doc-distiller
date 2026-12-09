# API package

Generated from [https://open-meteo.com/en/docs](https://open-meteo.com/en/docs) via Official HTML docs (forecast parameter table normalized to OpenAPI). Total operations parsed: **1**.

## Authentication

See `interfaces.json` for the operation-level declared security scheme. Provide `API_TOKEN`/`token` where applicable. Generated smoke tests are opt-in to avoid unintended network calls.

## Files

- `interfaces.json`: methods, paths, parameters, authentication metadata.
- `client.py`: typed Python client methods.
- `smoke_tests/`: one opt-in pytest file per parsed operation.

Run: `DOC_DISTILLER_RUN_SMOKE=1 pytest smoke_tests/ -q`. Generated test invocation arguments are heuristics; inspect required business-specific inputs before running.
