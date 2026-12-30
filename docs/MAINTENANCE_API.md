# Maintenance advisory API

Separate FastAPI application `maintenance.api:app` in backend. Use only with an isolated synthetic repository and the existing controller bearer authentication. Reads require a stored scenario matching synthetic regeneration with optional platform-bank capacity up to eight. Standard single-capacity blocks cannot be reduced to a positive lower capacity.

POST `/api/v1/scenarios/{scenario_id}/maintenance/plan` with the current version and matching 64-character lowercase snapshot fingerprint. Replace the example fingerprint.

```json
{"version":1,"snapshot":"0000000000000000000000000000000000000000000000000000000000000000",
 "program":{"version":"maintenance-1","requests":[
 {"id":"renew","resource":"BLK_GZB_ALJN_DN","earliest":1200,"latest":18000,
 "duration":1800,"priority":3,"mode":"closure"}]}}
```

Supply 1 to 8 unique mandatory jobs, seconds from scenario origin, latest inclusive finish deadline and priority 1 to 100. Optional fixed_start locks a job. Omit capacity for closure. Mode reduced requires positive integer capacity strictly below nominal.

VALIDATED_OPTIONS returns up to three options with windows, full plans, train IDs affected, weighted and total delay, additional_weighted and additional_total against the ineligible reference, completed and roster counts, hourly throughput, verdict, validation ID, fingerprints, source, solver status, solver_gap, selected_gap, explanation and limitations. Solver gap describes the CP attempt for that tuple. Only a CP selection has selected_gap. Search traces include timings and rejection evidence. INFEASIBLE certifies impossible work placement. NO_FEASIBLE_OPTION_FOUND means no validated result within search limits. Both return empty options. No reference can substitute for mandatory work.

GET `/api/v1/scenarios/{scenario_id}/maintenance/options/{option_id}` replays and revalidates the cached option for the same user and scenario. Cache is process-local, 48 entries, 600 seconds. Missing or expired entries return 404. Snapshot mismatch or failed review returns 409, unsupported input 422 and busy worker 429. One request per process runs at once. Both routes check the head again before return. No acceptance endpoint or persistence.
