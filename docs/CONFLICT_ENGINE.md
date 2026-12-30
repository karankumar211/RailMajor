# Canonical conflict engine

Phase 4 is advisory. No signalling, interlocking, dispatch execution or certified safety judgement is involved.

## Entry points

From backend import detect from app.services.conflicts.detector. Call detect(scenario, snapshot, horizon, plan=None, policy=Policy()). This pure operation returns a frozen Report containing evidence, assumptions, coverage, policy, detector version, scenario and snapshot fingerprints, state version, wait dependencies and participating train IDs. Build its [graph](CONFLICT_GRAPH.md) with graph(report) or serialize(report) from the graph module. The mutable NetworkX object is a disposable view. The exhaustive keyword selects the reference search over the same projection.

The historical app/services/conflict_detection.py uses database movements and a simple graph. Pairwise intersection cannot represent aggregate capacity, parallel violations or clearance without overlap. The legacy dashboard and its optimizer and recommendation routes retain their old schemas. Canonical consumers must use the scenario path.

## HTTP

Use controller-authorized credentials under /api/v1/scenarios/{scenario_id}/conflicts (also mounted under /api). The repository selects the current snapshot or replays version=N. horizon is an exclusive absolute simulation second, defaulting to plan horizon or scenario limit. Staleness compares the result against the head read for this request. No incident rows, decisions, caches, migrations or head updates are produced.

| Method and suffix | Result |
| --- | --- |
| GET base | Report with stale flag |
| GET /graph | Graph with dependencies, coverage and stale flag |
| GET /{conflict_id} | One matching finding, otherwise 404 |
| POST /evaluate | Report plus graph for an Evaluation object with optional plan and policy |
| POST /compare | Requires plan and returns both reports and their differences |

GET accepts conflict_type, resource, train, min_severity and source. Filters select conflicts only. All trains, intervals and coverage retain their original scope where returned. Both POST methods also accept DispatchPlan directly. Invalid input or plan context yields 422. An empty object evaluates baseline demand. For example, a policy may contain {"headways":[{"resource":"B","basis":"entry","seconds":90}]} with B replaced by an existing physical resource.

## Algorithms and cost

[Projection](OCCUPATION_PROJECTION.md) maps the remaining routes into uses. intervals.group removes exact duplicates and partitions by physical resource. capacity.sweep orders occupation and disruption endpoints together. At each boundary remove endings, insert starts, and evaluate the next open-right segment with the minimum capacity in effect. Sum the largest active demand per distinct train. Preserve all participants on each violating segment. No automatic rescheduling hides excess demand.

For n uses and affected restrictions per resource, sorting takes O(n log n) time and event storage O(n). The sweep rescans active sets per segment and sorts violating evidence. A dense boundary sequence can require quadratic work and quadratic evidence volume. Rolling headway windows and junction comparisons visit candidate pairs, potentially quadratic per rule. Folding entry findings into capacity segments currently searches those segments linearly per finding. Final sorting and hashing also depend on output size and evidence length. Memory includes all returned evidence. reference.py separately rescans every boundary segment and enumerates pairs. It shares projection, classification and evidence formatting, so agreement cannot detect every shared error. See [benchmark](CONFLICT_BENCHMARK.md).

## Integration boundary

Phase 5 should independently check DispatchPlan against Scenario and Snapshot, including continuity, complete stopping and holding coverage, releases, route permissions and all temporal constraints. Return ValidationResult with Violation evidence. Conflict counts alone cannot establish feasibility. Phase 7 can supply explicit candidate occupations bound to the same version and compare outcomes before validation. Keep plan generation separate from this read-only assessment.
