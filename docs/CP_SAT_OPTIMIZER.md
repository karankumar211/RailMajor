# Phase 7 advisory optimization

The entry point in backend/app/services/optimization/service.py is optimize(s, state, events, p, cfg, supplied=None, cancelled=None). Inputs are a canonical Scenario, an immutable Snapshot, the complete ordered authoritative journal, trusted ValidationPolicy and Config. The optional supplied baseline is a DispatchPlan. Preflight replays the journal before model construction. Neither SQL nor HTTP is imported by the engine.

1. Verify scope, history, policy completeness and finite sizes.
2. Generate all five fixed Phase 6 baselines on the same inputs. Independently assess matching candidates, including an optional supplied plan.
3. For full journeys build the physical resource [model](CP_SAT_MATHEMATICAL_MODEL.md). Probe the selected complete hint. Solve with [bounded settings](SOLVER_CONFIGURATION.md).
4. Read assignments, including optional presence literals, in route order. Construct canonical stations, occupations, holds and an explicit terminal outcome per train. Keep NOT_VALIDATED on the plan. Bind scenario, snapshot, state version, configuration, operational policy and model metadata.
5. Independently validate every extracted plan. Compare the integer objective with the independent metrics, then compare against validated full-scope conventional plans. Follow the [selection rules](OPTIMIZATION_STATUS_AND_FALLBACK.md).

Evidence lists station track and departure differences against the selected reference, holds and adjacent exclusive-resource uses with release, entry and measured gap. Equality identifies touching intervals. The records describe a schedule and establish ordering, without claiming a causal explanation for a particular solver choice. Per-class delays and waiting, utilization and Phase 5 metrics are available for accepted raw results. Inspect violations and native termination alongside the selected result.

Rolling CP-SAT is unsupported. The explicit rolling path returns a baseline assessment with boundary obligations and no complete recommendation eligibility. No automatic decision or physical execution exists. See [constraints](OPTIMIZATION_CONSTRAINTS.md), [API](OPTIMIZATION_API.md) and [development results](OPTIMIZATION_VERIFICATION.md).
