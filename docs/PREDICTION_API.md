# Advisory forecast API

From backend run `.\.venv312\Scripts\python.exe -m uvicorn prediction.api:app` with the existing controller authentication configuration and an initialized scenario store. This separate process uses require_controller on all three operations.

* GET /api/v1/prediction/models returns active status, identifier and scope.
* POST /api/v1/scenarios/{scenario_id}/prediction/eta takes version (1 through 500), snapshot (lowercase SHA-256), optional historical (default false) and item.
* POST /api/v1/scenarios/{scenario_id}/prediction/batch replaces item with items (1 through 20 queries).

Example item
```json
{"train":"T1","index":0,"policy":"FCFS","task":"runtime"}
```
Choose runtime or delay and the actual policy. Index is zero-based, at most 199. Use the exact entry event version and snapshot fingerprint. Historical queries require explicit opt-in. Reject a stale head at admission (409). Check current, historical and stale again in the response because the head can advance while scoring.

Two simultaneous assessments per process are allowed (429 when busy). Inputs exceeding 60 trains, 500 resources, arcs or total legs, or 100 disruptions are rejected (422). Forecasts use seconds. Inspect prediction diagnostics for unsupported evidence, fallback and uncertainty availability. No endpoint writes events, dispatches a train, accepts a model or starts training.
