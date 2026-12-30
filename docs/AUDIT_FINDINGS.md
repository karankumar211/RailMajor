# Phase 0 findings and Phase 1 disposition

The baseline was the dirty backend branch at fe2a3b7. Setup, UI/contracts, generation, state persistence and conflict detection were partial. Historical Stage 5 was missing its defining CP-SAT and independent validation deliverables.

## Reproduced in Phase 0

* Five direct scripts executed 17 test functions. The 14 API checkpoints and 13 CRUD cases overlap this count.
* Seed 42 produced 20 trains, 56 API resources, 148 open conflicts, 296 recommendations and a 19-node, 52-edge simple graph.
* Of 148 top choices, 100 cleared the original overlap and 48 persisted under the existing local projection. Zero-hold projections reported downstream conflicts in 146 cases. These are diagnostics for one scenario.
* Empty SQLite migration failed on disruption_events. Oxlint failed to load a native binding.
* Historical 60/60, 9/9 and 59/59 claims remain **unverified**. No matching evaluation artifacts were located.

## Remaining defects after stabilization

The priority heuristic still uses overlap duration and loop existence. Candidate feasibility is asserted without independent validation. Acceptance can mark unresolved conflicts resolved. Preview and committed schedule shifts differ. Downstream conflict counts omit baseline subtraction. Simple graph edges collapse repeated train pairs. Positive headways, shared-track semantics, capacity scheduling, enforceable closures and weather-aware runtimes remain incomplete.

Generation still uses the current date, UUIDs and demonstration decisions. Predictions and scoring formulas are synthetic. Section filtering and twin clock semantics remain incomplete. No reproducible research benchmark, CP-SAT, independent validator or discrete-event engine is claimed.

Phase 1 addresses initialization, authentication, destructive reset prevention, test isolation and tooling. See ../PROGRESS.md for measured results.
