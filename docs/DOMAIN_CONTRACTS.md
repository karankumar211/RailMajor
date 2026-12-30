# Domain contracts

All operational values are configurable research assumptions. They have no certified railway authority. Contracts live in backend/app/domain and use frozen Pydantic models with tuples and forbidden extra fields.

* infrastructure.py models stations and physical resources. Each directed arc has source, target, direction and a physical block ID. Occupancy belongs to that resource. Shared opposite arcs use one capacity-one block. Independent directions use different blocks. MultiDiGraph keys preserve parallel arcs. Reachability alone cannot determine feasibility.
* Platforms and passing loops are station resources with length, class permissions, direction, speed, capacity and holding eligibility. Stations carry minimum dwell. Junction groups list incident arcs assumed to be incompatible. Track lengths are metres and speed limits are integer km/h.
* trains.py preserves the corridor identifiers, names, numbers and classes. Stops are ordered and each adjacent pair references an arc. Train direction is the service designation. Branch legs may change local track direction. Release, initial delay, initial position, lifecycle, compatible platforms and optional length are distinct inputs. Synthetic passenger counts and priorities use the order Rajdhani, Express, Passenger, Freight.
* disruptions.py models train delay, track closure, unavailable platform, maintenance, speed limit, weather and reduced capacity. Targets must exist and match the disruption type. See TIME_SEMANTICS.md.
* state.py binds a snapshot to a scenario ID, fingerprint, state version and simulation time. Position timestamps can be scheduled, predicted or actual. Phase 3 extends Snapshot in place with typed lifecycle, timing, resource, diagnostic and event references. See DIGITAL_TWIN.md.
* dispatch_plan.py binds proposed output to the same input identity and version. Train plans carry ordered occupations, routes, scheduled stops with platforms, holds and completed or deferred status. The algorithm, horizon, generation status and metrics describe provenance. Only NOT_VALIDATED is allowed on a plan. A separate ValidationResult represents validity and structured violations. No algorithm can assert independent approval through the plan field.

Structural checks cover IDs, references, route continuity, permissions, time ordering and parameter bounds. Phase 4 assesses temporal conflicts, headways and capacity. Phase 5 checks explicit hold backing and resource permissions. The legacy optimizer is unchanged.

## Phase 3 contracts

app/domain/events.py defines Event, Movement and TransitionError. app/domain/state.py retains StateKey for dispatch and snapshot identity. Position uses a stop index and a tuple of Timing records. ResourceState holds Occupant records and the most recent release. The snapshot is frozen with tuples throughout. The generator and scenario schema remain unchanged. Phase 5 adds operational assessment.

## Phase 4 assessment

conflicts.py adds frozen Use, Policy, Projection, Finding, Conflict, Dependencies and Report models. Scenario 2.0, its fingerprints and authoritative Snapshot remain unchanged. Policy carries optional ordered movement mappings, direction rules and wait evidence. Use [projection](OCCUPATION_PROJECTION.md), [taxonomy](CONFLICT_TAXONOMY.md) and [graph and reconciliation](CONFLICT_GRAPH.md) together. Report coverage and assumptions must travel with the results. DispatchPlan stays NOT_VALIDATED.

## Phase 5 validation

DispatchPlan keeps NOT_VALIDATED. It accepts optional snapshot_fingerprint. TrainPlan adds optional Boundary(resource_id, stop_index), IN_PROGRESS, HELD and ALREADY_COMPLETED. Existing payloads remain structurally compatible. Operational checks require all trains, explicit remaining station intervals and consistent boundary obligations. Scenario and snapshot serialization remain unchanged.

The prior binary ValidationResult remains available for compatibility. app/services/validation/contracts.py extends Violation with Issue and adds the frozen three-way ValidationReport bound to StateKey. Use the [coverage matrix](VALIDATION_COVERAGE.md) and [integrity rules](VALIDATION_INTEGRITY.md) for canonical plans.

## Phase 6

Derived carries the unchanged source fingerprint, profile and separate Scenario with a trusted ValidationPolicy. Directed arc pairs plus resource identify nested junction uses. DispatchPlan adds optional policy_fingerprint and configuration_fingerprint. Older payloads still parse. Enriched plans bind both operational rules and Limits. The validation service rejects a supplied operational fingerprint that disagrees with its own calculation. Canonical scenario and twin fingerprints remain unchanged. Refer to [synthetic parameters](SYNTHETIC_RAILWAY_PARAMETERS.md).

## Phase 7

Config binds solver limits, horizon, objective and warm mode to the candidate configuration fingerprint. The result envelope separates raw canonical plan and report, solver evidence, selected reference and fallback. See [API](OPTIMIZATION_API.md).
