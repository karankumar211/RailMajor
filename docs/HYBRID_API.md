# Authenticated recommendation generation and review

From backend launch `.\.venv312\Scripts\python.exe -m uvicorn hybrid.api:app` with an isolated initialized preview database and existing controller authentication. This standalone application does not mount or change production routes. Use a single worker for process-local review.

## Generate

POST /api/v1/scenarios/{scenario_id}/recommendations

Supply version as a positive JSON integer up to 500 and snapshot as the current lowercase SHA-256 hex fingerprint. The optional boolean learned defaults to true. Set it to false to omit learned proposal generators. Unknown body fields are rejected. The server derives the trusted research-1 policy itself.

The response carries status, scenario fingerprint, state_version, snapshot fingerprint, horizon, advisory and approved flags, projected conflicts, detector coverage gaps, regression diagnostics, per-source attempts, conventional portfolio winner, diversity, fallback indicator, measured seconds and options. Each option contains a full plan, ID, source, change evidence, conflict links, delay estimates, EDD comparison, throughput, solver evidence, independent validation ID and verdict, timing and limits. The domain plan retains its original validation_status field. The separate fresh validation record supplies the verdict.

## Review

GET /api/v1/scenarios/{scenario_id}/recommendations/{recommendation_id}

Use the same controller identity and scenario. A process-local 96-entry cache expires after ten minutes. Recheck the head, authoritative journal, exact plan and validation ID before returning evidence. A missing, evicted, expired or differently scoped review returns 404. Restarting the process clears the cache. There is no durable audit log.

Both requests require the existing require_controller dependency. No actor identity, schedule, trained model or solver budget is accepted in the request. Stale or advanced state returns 409. Oversized inputs return 422. The concurrency limit is one per process with 429 for busy requests. Bounds are 30 trains, 500 resources, arcs or total route visits, 100 disruptions and 500 events. Learned methods have stricter support limits. A provider failure leaves other independently valid candidates available. The API has no accept, dispatch, signaling or twin-write operation.
