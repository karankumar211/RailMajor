# Phase 14 | Synthetic maintenance planning

```mermaid
flowchart TD
 A[Authenticated controller and snapshot] --> B[Check scenario, policy and replayed journal]
 B --> C[Reference without new jobs]
 B --> D[CP-SAT work placement]
 C --> D
 D --> E[Distinct start tuples]
 E --> F[Private scenario with existing and new disruptions]
 F --> G[Replay history and generate EDD, Static and CP schedules]
 G --> H[Independent operational validation]
 H --> I[Verify mandatory intervals and residual capacity]
 I --> J[Rank valid tuples by weighted delay]
 J --> K[Return up to three for read-only review]
```

[Contracts and placement](../backend/maintenance/windows.py) sort the immutable maintenance-1 program by descending priority then ID. Each job j occupies one interval [s_j, s_j + d_j) in integer seconds with e_j <= s_j <= l_j - d_j. Fixed starts impose equality. No work begins before snapshot time. If observed occupancy exceeds residual capacity, the current second is excluded. Future clearance must be demonstrated by the schedule. Intervals on one resource cannot overlap each other or existing maintenance, track closures, unavailable platforms or capacity reductions. Adjacent intervals are legal. Even two reductions cannot share a resource. Different resources can be worked concurrently.

Each placement uses OR-Tools CP-SAT with one worker, seed 42 and a 0.5 s cap. Fixed uses the floor midpoint of the original start range. Early, late and the two interior thirds minimize sum(priority times absolute distance from target) over admissible integer starts. Early concerns interval feasibility only. Low demand minimizes occupied seconds overlapping work in the reference across 13 evenly spaced points plus occupation ends and starts minus duration. Locked requests override every heuristic. The early model retains the entire admissible domain, so its INFEASIBLE result can certify placement impossibility.

[Planner](../backend/maintenance/planner.py) checks each placement again, appends canonical disruptions to an isolated scenario and replays the journal. It reuses Phase 13 scheduling and validation with continuation prohibited. The strongest valid conventional schedule hints the full train model. A solver timeout cannot admit an unchecked schedule. CP incumbents must agree with independent cost. A second pass checks exact job identity, resource, timing, duration and mode and counts distinct trains at the left endpoint and each occupation start throughout each restriction. Complete valid schedules alone enter ranking. No simulation, interlocking interface, learned policy, authorization or state write occurs.

For arrival A_i and scheduled arrival D_i, delay t_i = max(0, A_i - D_i). Total delay T = sum(t_i). Weighted delay J = sum(w_i t_i) with canonical train weights. Select minimum J per tuple, then rank by J, sum(priority times start), and ID. Identical tuples share an evaluation. Return at most three. Delta J = J - J_reference and likewise for T. Affected trains differ in occupations or planned stops. Coverage = completed / roster. Throughput = completed / horizon hours. Missing references leave comparisons unavailable.

This bounded procedure limits repeated train solves. It cannot prove joint optimality or eliminate unsampled train-feasible windows. No crew limits, travel, adjacent-line protection, site access, engineering approvals or stochastic execution are modeled. See [API](MAINTENANCE_API.md) and [evaluation](MAINTENANCE_BENCHMARK.md).
