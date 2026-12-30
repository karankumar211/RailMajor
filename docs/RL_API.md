# Local research proposer

From backend, run `.\.venv312\Scripts\python.exe -m uvicorn railway_rl.api:app` only with an isolated initialized preview store and the existing controller credentials. No change to production routes is needed. Both endpoints use require_controller.

* GET /api/v1/rl/models returns the pinned identifier, version and operating scope.
* POST /api/v1/scenarios/{scenario_id}/rl/proposal requires a strict positive version and the current lowercase SHA-256 snapshot fingerprint. It accepts no model location or policy override.

Server checks replay the journal, verify the research-1 scenario, bound resource counts and confirm the head again after scoring. A stale request returns 409. One concurrent request is permitted per process, with busy responses returning 429. Limits are version 500, 20 trains, 500 resources, 500 arcs, 500 route visits and 100 disruptions. Unsupported evidence receives a diagnostic or 422. The learned scope is a complete 20-train initial scenario at time zero, 86400 s horizon, 300 s spacing, 180 s headway and 130 km/h configured block speed.

The server verifies the pinned registry digest in railway_rl/trust.py, model SHA-256 and schema, width, action bound and architecture. It loads only the policy state via CPU weights-only deserialization. The selected model uses deterministic masked inference. Rotation requires offline review of the new bundle and digest before restarting. No client can upload weights. The registry and its pin must come from trusted sources.

The returned advisory candidate has a separate validation verdict, validation record ID and model provenance. The candidate contract retains its own NOT_VALIDATED status. The independent record supplies evidence for the exact candidate. Only full-scope VALID outcomes are returned as plans. Incompatible artifacts or rejected candidates trigger an independent EDD run using the original ordering. A rejected EDD run returns no plan. No endpoint approves, persists or executes a proposal.

Measured local costs include 774 ms cold policy construction and load, 0.239 ms median masked forward decision (p95 0.418, p99 0.893 over 200 repeated calls), 391 ms median complete proposal over six cases and 8622112 traced peak Python bytes in a separate full call. Peak process memory was 425279488 bytes. The profile excludes network transport, controller authentication and database access.
