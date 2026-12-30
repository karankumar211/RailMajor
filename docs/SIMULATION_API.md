# Authenticated assessment API

Start the separate ASGI service from backend with .\.venv312\Scripts\python.exe -m uvicorn simulation.api:app. Supply the existing application's controller bearer token. No changes to the production entry point or database schema are required. Use only an authorized, already initialized scenario store.

* GET /api/v1/simulation/configurations
* POST /api/v1/scenarios/{scenario_id}/simulation/run
* POST /api/v1/scenarios/{scenario_id}/simulation/compare

Supply version, snapshot (64 hex characters), absolute horizon, and optional profile, historical, seed, policy, stochastic and events. Research profiles are verified on the server. Compare uses EDD or FCFS as the paired alternative. A single in-process slot, 25 trains, 200 legs, 150 resources, 200 arcs, 30 disruptions, 250 input events, 1000 generated events, 30000 reservation attempts and five cooperative wall seconds per arm bound synchronous work. No public optimizer or replan controls. The API returns summaries and unfinished IDs only. Stale input is rejected and the latest snapshot is rechecked after computation. Historical assessments remain advisory. No simulation event is persisted to the operational store.
