# Phase 8 offline configuration

The [frozen protocol](BENCHMARK_PROTOCOL.md) adds a v2 study configuration only. The two-second ceiling and 0.005 deterministic allowance differ from the 0.5-to-10 second sensitivity series with allowance 20. Record both counters and distinguish inferred stop causes. The following application settings remain unchanged.

# Bounded OR-Tools settings

Use backend/.venv312, Python 3.12.6 and ortools==9.14.6206. Install the complete requirements-dev.lock using the repository uv workflow. Both runtime and development locks include the native dependency. See VERIFICATION.md for commands.

| Config field | Default | Limit or interpretation |
| --- | --- | --- |
| horizon | required | positive integer at most 100000000 and within scenario |
| mode | full | full or rolling baseline only |
| objective | weighted_delay | fixed |
| warm | BEST | COLD, EDD, STATIC or BEST |
| seconds | 2 | positive through 30 |
| deterministic | 1 | positive through 20 solver units |
| workers | 1 | 1 to 4 |
| seed | 42 | nonnegative signed 32-bit |
| relative_gap | 0 | through 1 |
| absolute_gap | 0 | through 100000000 |
| max_variables | 100000 | through 150000 |
| max_constraints | 200000 | through 300000 |

The main search disables CP model presolve and uses linearization level zero to keep startup bounded for these experiments. The separate complete-hint verification fixes all hinted variables, uses one worker and a wall budget of min(0.25, seconds). An incomplete, rejected or timed-out hint is cleared. Hints provide no objective cutoff or guaranteed improvement. Cold runs still assess the conventional references.

Core preflight caps 200 trains, 1500 legs, 3000 resources, 5000 events, 200 disruptions and 150000 track-choice products. Further range checks precede construction. Size guards run during construction. They are guardrails, not native memory measurements. The API uses stricter limits. Baseline preparation, hint verification, model construction and independent validation are additional to native search time. Optional Python cancellation is cooperative before preparation, after baselines and before solving. The wall limit bounds an active native search.

Single-worker order and fixed seed support repeat checks. Wall-clock cutoffs, other workloads and multiple workers can change results. Record the deterministic model proto hash including accepted hints separately from the candidate digest.
