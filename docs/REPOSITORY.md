# Release map

Phase 18 keeps the local application, source imports and frozen research paths together. Paths below start at the Git root.

| Directory or file | Responsibility |
|---|---|
| Start-RailOpt.ps1 | Build the frontend and launch the local gateway |
| frontend/src/desk and frontend/src | Controller views, shared components, public site and legacy views |
| frontend/e2e16.mjs | Headless Chrome workflow, including the final analytics checks |
| backend/app | Core FastAPI application, contracts, authentication, ORM, services and routes |
| backend/console16 | Integrated gateway, evidence adapters and isolated development launcher |
| backend/alembic and backend/decision_audit | Main schema history and separate append-only ledger implementation |
| backend/simulation and backend/maintenance | SimPy execution and window search |
| backend/prediction, graph_learning, railway_rl and hybrid | Inference, proposals and candidate orchestration |
| backend/test_*.py and conftest.py | Backend regression discovery and temporary SQLite fixtures |
| backend/experiments | Development studies and immutable phase-specific evidence |
| backend/experiments/phase10/registry, phase11/fits and phase12 | Fitted estimators, graph weights and PPO artifacts |
| backend/experiments/phase17 | Frozen protocol, matched cases, checks, charts, aggregates and measured logs |
| docs and docs/screens* | Design records, limitations and versioned browser evidence |
| docs/academic | Submission report, technical handbook and teammate guide |
| tools/release | Catalogue and publication tooling, isolated from the application |

## Organization decisions

The core package layout, tests and model registries are coupled to imports, source fingerprints and relative artifact manifests. They remain in place. Older UI pages support the classic build. Earlier screenshots, alternative fits and failed outcomes are historical evidence. None were pruned. New browser captures go to screens18 using RAILOPT_RELEASE_CHECK=1. The Phase 17 directory retains exactly four measured log files by explicit exception. Backend bytes are preserved through Git attributes to avoid checkout newline conversion.

The release excludes virtual environments, compiled bundles, node_modules, local settings, credentials, SQLite files, test caches, temporary Office files and private backups. The two legacy tracked sidecars are removed from the Git index only. Their local files remain beside the original database. Prior commits retain their history. Use a fresh clone for branch comparisons so old tracked database paths cannot collide with local files. No migration of the original database is required.

## Verification

See [release checks](VERIFICATION.md), [final study](FINAL_EVALUATION.md), [limitations](RESEARCH_LIMITATIONS.md) and [demo](DEMO.md). Run tools/release/catalog.py from backend with Python 3.12 to refresh the route and ORM inventory. The separate decision_events table is described in the handbook.
