# Phase 6B advisory scheduler

backend/app/services/dispatch/dispatcher.py exposes dispatch(scenario, state, history, policy, horizon, algorithm, limits). The input policy is the trusted operational ValidationPolicy. The algorithm is a ranking name. Use immutable inputs, a complete ordered event tuple and absolute end seconds. The package imports neither HTTP nor database services. No reservation or hold changes the twin.

## Constructive algorithm

~~~text
check scope, budget, journal replay and static eligibility
seed the private calendar with history and current uses
while within the window and obligations remain
    rank ready requests, prioritizing irrevocable in-block entries
    try each origin admission or departure and landing bundle
    on rejection record blockers, holders and availability events
    on success commit the bundle and advance that train's route position
    repeat at the same instant only after measurable progress
    otherwise jump to the earliest request or availability event, or stop
build complete roster with boundary obligations where possible
submit every constructed plan to independent Phase 5 validation
~~~

The queue is a deterministic scan of outstanding requests. Release, minimum dwell completion, movement completion and restriction or clearance boundaries determine event times. No one-second polling. Requests for origin access can queue off network before admission. A released request still unserved at the cutoff stalls construction. Later releases are explicitly DEFERRED. Current entries retain actual timestamps. A train already running must secure a landing from its actual entry or construction stops. The minimum future handover after an open current entry is one second beyond now. A hold started in history retains its original start and a proposed end. Terminal history produces ALREADY_COMPLETED.

COMPLETED trains clear their destination. IN_PROGRESS and HELD trains carry the last physical resource and route index. An exact handover at the end can be postponed at a permitted holding location to preserve an unambiguous continuing occupation. A proposed continuing hold can extend one second beyond the window as a boundary witness. It implies no actual release. Future windows require fresh assessment.

## Bounds and outputs

Default limits are 2,000 event passes, 50,000 interval checks, 20,000 train attempts, depth two and no wall deadline. Integer simulation time and fixed budgets drive the reproducibility runs. Optional timeout_ms is a cooperative construction deadline. Validation of a constructed plan still runs. STALLED includes exhausted search budgets, unavailable active landings, unserved releases and no further movement within the scenario. TIMEOUT and UNSUPPORTED_INPUT are separate. A failed construction returns diagnostics and conservative roster obligations, without an eligible plan. COMPLETE and HORIZON_LIMITED indicate only construction scope. Plans retain NOT_VALIDATED alongside the independent report. No fallback is silently executed.

Per event sorting costs O(T log T) for T trains. A bundle considers compatible station choices, with calendar cost described in [reservations](RESOURCE_RESERVATION.md). History replay and independent validation add separate costs. Rows and decisions are retained. Storing alternatives can cost O(T) per decision. The method provides no optimality proof.

Phase 7 should consume the same frozen derived scenarios, snapshots, journals, horizons and policy registry. Emit identical DispatchPlan outcomes and submit every solution to the independent validator. Compare on paired complete rosters and report withheld or partial results. No mathematical optimizer or simulator is part of this phase.

See [policies](DISPATCH_POLICIES.md), [wait diagnostics](DEADLOCK_AND_STARVATION.md), [API](DISPATCH_API.md) and [benchmarks](BASELINE_BENCHMARK.md).
