# Graph advisory API

From backend run `.\.venv312\Scripts\python.exe -m uvicorn graph_learning.api:app` against an initialized research store. All operations use require_controller. The separate application can be mounted in Phase 16 after review.

* GET /api/v1/graph-learning/models lists the server-selected research model.
* POST /api/v1/scenarios/{scenario_id}/graph-learning/graph reconstructs the graph.
* POST /api/v1/scenarios/{scenario_id}/graph-learning/precedence returns assessment evidence.

Body fields are version (1 to 500), snapshot (64 lower-case hex characters), optional historical (false) and horizon (1 to 86400). Use the actual fingerprint for that scenario and version. Stale current requests return 409. Historical replay is explicit. Only the trusted research-1 scenario profile is supported. A second head check rejects advancement during scoring.

Two concurrent requests per process, 60 trains, 500 resources, 500 arcs, 500 route visits, 100 disruptions, 2000 pairs and 12000 directed edges are the upper limits. Unsupported payloads return 422 and busy requests 429. Learned predictions require initialization, 20 trains, full horizon, standard spacing, headway, block speed and length evidence. Other accepted graphs use EDD. No result grants movement permission. Training, uploads and mutation endpoints are absent.
