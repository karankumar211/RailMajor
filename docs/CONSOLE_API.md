# Unified development gateway

[Startup and demo](LOCAL_DEMO.md) | [Implementation](../backend/console16/gateway.py)

The loopback gateway serves the compiled SPA and routes extension requests before delegating to the original FastAPI app. Its OpenAPI page describes extension routes. The core app still owns its original APIs and WebSocket implementation. Existing independent entry points are unchanged. Session bearer tokens come from core authentication. The development database uses core p3_001 and independent decision_revision p15_001. The launch script sets the explicit SQLite path before application imports or migrations.

All paths below are relative to /api/v1. S denotes scenarios/{scenario_id}. Supply the existing bearer token for controller operations. Inputs use the current snapshot fingerprint and version. Times are integer seconds from scenario origin unless specified. Weighted costs use priority-seconds.

| Area | Method and path | Console use |
|---|---|---|
| Accounts | POST auth/register, auth/login | Local controller access |
| Catalog | GET console/catalog | Authenticated identity and seven seeded case IDs |
| Snapshot | GET console/{key}, GET S/twin/state | Scenario, journal-derived entry references, current twin and ten-second update detection |
| Conflict engine | GET S/conflicts, GET S/conflicts/graph | Console composite calls the same detector under the trusted research policy |
| Validation | POST S/plans/validate, S/plans/evaluate-objective | Independent gate invoked within presentations and decisions |
| Optimization | POST S/optimization/cp-sat, S/optimization/compare | CP-SAT contributes candidates to hybrid and maintenance portfolios |
| Hybrid | POST S/recommendations | Preview preserved. Console uses audited display |
| Audit presentation | POST audit/scenarios/{scenario_id}/display | Hybrid scope or maintenance query, Idempotency-Key per submission |
| Controller action | POST audit/decisions | Accepted, rejected, modified or maintenance_reviewed |
| Simulation | POST console/{key}/trial, S/simulation/run, S/simulation/compare | Trial exposes event history and branch-only disruption controls |
| Regression | GET prediction/models, POST S/prediction/eta | EDD runtime and arrival intervals at recorded entry snapshots |
| GNN | GET graph-learning/models, POST S/graph-learning/precedence | Initial snapshot research suggestions |
| PPO | GET rl/models, POST S/rl/proposal | Initial snapshot masked research proposals |
| Maintenance | POST S/maintenance/plan | Preview preserved. Console uses audited display and review |
| Archive | GET audit/history, audit/verify, audit/replay/{sequence}, audit/export/{json or csv} | Authenticated history, reconstruction and verified downloads |
| Analytics | GET console/research | Read-only Phase 8 and 10-15 aggregates, values and source filenames |

Example trial body using the current version and actual fingerprint in place of the placeholder.

```json
{"version":5,"snapshot":"replace_with_current_fingerprint","policy":"EDD","block":"BLK_GZB_ALJN_DN","kind":"track_closure","start":1200,"duration":1800}
```

Supported policies are EDD, FCFS, STATIC, DELAY and AGING. Kinds are none, track_closure and weather. Both arms use the same replayed event history, horizon and private disruption. No trial writes to twin storage. Compare status and unfinished IDs before interpreting totals. The paired policy is FCFS for EDD, otherwise EDD.

Missing or invalid credentials return 401. The client clears expired sessions. Conflicts and stale decisions use 409, validation errors 422 and busy services 429. Check the server receipt and audit history before retrying. A fresh manual submission creates a new key. The console exposes no physical execution or maintenance authorization controls.

See [audit](AUDIT_API.md), [hybrid](HYBRID_API.md), [maintenance](MAINTENANCE_API.md), [simulation](SIMULATION_API.md), [prediction](PREDICTION_API.md), [GNN](GNN_API.md), [PPO](RL_API.md) and [optimization](OPTIMIZATION_API.md).
