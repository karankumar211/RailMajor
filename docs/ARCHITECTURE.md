## Phase 16 | Development gateway

[Gateway matrix](CONSOLE_API.md). The loopback ASGI composition serves compiled React assets, registers authenticated research and audit routes, and delegates remaining requests to the existing FastAPI application. The launcher selects a separate SQLite file before importing storage and runs both Alembic configurations. Simulation branches use private scenarios and replayed history. Analytics read saved measurements only.

## Phase 15 | Advisory decisions and replay

The [audit extension](AUDIT_ARCHITECTURE.md) uses a separate Alembic version table in the same isolated SQLite store. The [authenticated API](AUDIT_API.md) archives server presentations, revalidates advisory decisions and reconstructs prior snapshots.

## Phase 14 | Synthetic maintenance planning

The [maintenance planner](MAINTENANCE_ARCHITECTURE.md) branches synthetic snapshots and validates complete schedules for mandatory intervals. The [separate controller API](MAINTENANCE_API.md) supports planning and temporary review only.

## Phase 13

The [hybrid engine](HYBRID_ARCHITECTURE.md) binds every candidate to the same authoritative replay and policy. Only full-scope independently validated candidates enter the deduplicated weighted-delay ranking. The [standalone API](HYBRID_API.md) supports generation and ephemeral revalidated review. The main application remains unchanged.

## Phase 12

The [masked PPO research subsystem](RL_ARCHITECTURE.md) reuses the Phase 9 online simulator with private reservation probes and an order-selection bridge. The [standalone proposer](RL_API.md) returns only independently validated full-scope plans or diagnostics. No PPO component is mounted in the main application. The conventional fallback uses original EDD ordering.

## Phase 11

The [graph subsystem](GNN_ARCHITECTURE.md) constructs block competition graphs and predicts feasible teacher preferences. The [separate API](GNN_API.md) has no training or execution path. The experimental scheduling adapter is confined to backend/experiments/phase11. Existing dispatch, optimization, validation and simulator source remains unchanged.

## Phase 10 advisory prediction

The [regression subsystem](REGRESSION_ARCHITECTURE.md) shares entry-time features between offline simulation records and immutable twin event replay. A separate [controller API](PREDICTION_API.md) reads versioned snapshots and verified local models. No forecast enters the simulator, validator, optimizer or signalling path.

# Phase 9 simulation boundary

[Isolated simulation](SIMULATION_ARCHITECTURE.md) runs on SimPy with the canonical reducer, independent observation ledger and existing validated dispatcher and optimizer. A separate [assessment API](SIMULATION_API.md) reads authorized state. Experiments write only local research artifacts. [Measured outcomes](SIMULATION_BENCHMARK.md) and [data contracts](ML_DATASET_SCHEMA.md) are separate from planned figures.

# Architecture through Phase 8

The offline [benchmark](BENCHMARK_PROTOCOL.md) imports the canonical generator, reducer, dispatcher, v1 model, extraction and validator. The v2 subclass stays in experiments/phase8. The reproducible study reads no operator database and serves no routes. It stores experimental evidence in local files only. Historical checkpoints have no operational authority.

# Architecture after Phase 7

The canonical scenario API feeds the [digital twin](DIGITAL_TWIN.md). Its independent reducer updates one immutable snapshot per accepted event. The SQLite repository is the authoritative store. Historical dashboard state remains isolated. [Event contracts](EVENT_CONTRACTS.md), [lifecycle rules](STATE_MACHINE.md) and [replay](STATE_REPLAY.md) define its interfaces.

The [canonical conflict engine](CONFLICT_ENGINE.md) reads the scenario and selected snapshot through the twin repository. Pure projection, resource scanning, severity and graph construction are independent of the HTTP and database layers. Results exist only for the request. The dashboard keeps its legacy conflict service. There are no Phase 4 migrations.

The [independent validator](INDEPENDENT_VALIDATOR.md) consumes authoritative scenario, snapshot and journal data with an untrusted explicit plan. It performs its own resource and timing checks. The two read-only plan routes issue request-local reports. No Phase 5 migration or controller decision is involved.

[Enrichment](SCENARIO_ENRICHMENT.md) creates separate canonical datasets. The server selects trusted assumptions by profile. The [advisory dispatcher](BASELINE_DISPATCHER.md) reconstructs a private calendar from events, proposes a full roster and independently validates each plan. [Dispatch routes](DISPATCH_API.md) recheck freshness without persisting results. No schema migration was needed.

The [CP-SAT engine](CP_SAT_OPTIMIZER.md) runs bounded full-journey optimization over the same trusted inputs. Read-only routes separate native results from independently revalidated conventional fallback. No model, solver or route writes railway state. Phase 7 adds no persistence.

Revision p3_001 follows p2_001 and adds twin_heads and twin_events only. Both reference their scenario scope. The frozen Phase 1 DDL and Phase 2 revision remain unchanged. Startup verifies revision and required tables before account provisioning. An outdated database requires an explicit backed-up migration. No automatic upgrade occurs. On an isolated development database run python -m alembic upgrade head from backend before starting the service.

## Preserved Phase 2 architecture


React and Redux Toolkit Query still consume FastAPI's historical section, conflict, simulation, decision and audit interfaces. WebSockets refresh the historical dashboard. No railway control interface exists.

## New data path

1. A controller posts configuration or a signed-in user with the controller role imports a versioned exchange document. The CLI can append a generated scenario locally.
2. The pure generator reads static corridor templates and a local seeded RNG. The immutable Pydantic domain layer checks structure and computes a canonical fingerprint. It has no ORM, HTTP or frontend dependency.
3. The SQLAlchemy adapter in backend/app/database/scenarios.py writes the canonical aggregate and its read projections in a single transaction. Conflicts, recommendations, predictions, simulation runs and decisions are never generated here.
4. A controller can list scenarios, read projections or export an immutable input. Scenario scope separates datasets. Controllers share the catalog. There is no per-controller ownership policy.

## Storage boundary

Users are global. Existing infrastructure, trains, schedules, movements, disruptions, predictions, conflicts, candidate actions, simulation runs, recommendations and decisions remain together in their original tables under the reserved legacy scope. The old section name default aliases legacy. No historical times, keys or route semantics are guessed or converted. Legacy data cannot be exported as canonical input without a future explicit conversion.

Each new scenario owns its infrastructure, trains and disruption definitions inside scenario_records.canonical_json. The separate scenario_items projection key is (scenario_id, category, item_id) with a foreign key to the parent. No new train ID is passed to an unscoped legacy ORM service. Named selections on legacy endpoints are rejected. The legacy test fixture exists only to exercise the earlier software on isolated databases. Fresh databases have no historical dashboard rows.

## SQLite upgrades

The Phase 1 schema was frozen to alembic/baseline_f91a4b61dde1.json before changing ORM models. Online upgrades use a SQLite write transaction. Empty databases execute the frozen DDL and stamp the predecessor. Valid predecessors apply p2_001, which creates the two new tables and a reserved legacy record. Existing head databases are checked. Unknown and incomplete schemas fail closed. Both earlier migration files are unchanged. No destructive downgrade is supplied.

Extra legacy tables may persist. PostgreSQL and offline SQL generation are outside the verified upgrade path. New revisions need explicit guard updates. See VERIFICATION.md for the fresh and copied database checks.
