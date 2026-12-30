# Phase 5 independent operational validator

The pure entry point in backend/app/services/validation/validator.py is validate(scenario, state, plan, policy, history, horizon). Pass a canonical Scenario, authoritative Snapshot, DispatchPlan, ValidationPolicy, tuple of Event records and an absolute integer horizon. It returns a frozen ValidationReport. The caller owns input selection. No service writes are required.

## Separation of responsibilities

1. Pydantic checks structure, reference integrity in the scenario, order and positive intervals. Malformed HTTP payloads yield 422.
2. Phase 4 projects demand and identifies potential conflicts. Its zero-finding reports can omit essential operational evidence.
3. Phase 5 reconstructs required alternating station and block occupations from route position and actual entries. It checks explicit candidate rows against these requirements, replays history and evaluates restrictions, resource concurrency and movement separation independently.
4. Objective evaluation reports service impacts. No claimed score or generation status changes a hard verdict.
5. Any future consideration by a human controller requires a fresh server-side assessment. No approval, execution or physical control occurs here.

The validator imports immutable infrastructure, train, plan, event and state types, separation and junction contracts and the Phase 3 event reducer. Shared data, reducer semantics and research assumptions can contain common errors. It calls neither the Phase 4 detector nor its projection. Optional compare_findings checks assessment context and lists the detector count and validator hard codes. Its caller must pair the same candidate and policy. This diagnostic cannot change a verdict.

## HTTP

Controller credentials are required under /api/v1/scenarios/{scenario_id}/plans (also mounted under /api). POST /validate and POST /evaluate-objective both return the entire report, metrics, historical, stale and current_valid. The request contains plan, version and horizon. Optional historical defaults to false and policy defaults to the server-owned standard profile. This profile requires length and prohibits continued restricted occupation. HTTP callers cannot override constraints. Additional movement maps require trusted server configuration through the pure interface.

Wrong scenario input gives 422. Requesting an older version without historical mode gives 409. Explicit historical mode replays the selected version and never marks it current. A well-formed candidate with an operational defect normally returns 200 with INVALID. Unavailable evidence can produce INDETERMINATE. No speculative violations are persisted.

## Future callers

Phase 6 and Phase 7 should emit unvalidated plans with every train, current entries, exact remaining stops, holds, movement and boundary rows. Bind snapshot_fingerprint and state_version. Recompute against the current journal and trusted policy before any use. Preserve unfinished obligations between windows. Reject INVALID and withhold INDETERMINATE. A VALID report is limited to the assessed model and window. No dispatcher, optimizer or recovery mechanism is included.

See [rules](OPERATIONAL_CONSTRAINTS.md), [coverage](VALIDATION_COVERAGE.md), [objectives](OBJECTIVE_FUNCTION.md), [integrity](VALIDATION_INTEGRITY.md) and [verification](VALIDATION_BENCHMARK.md).
