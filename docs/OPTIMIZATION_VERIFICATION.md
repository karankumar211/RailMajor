# Phase 8 verification

See [formal results](OPTIMIZATION_BENCHMARK_RESULTS.md), [performance investigation](SOLVER_PERFORMANCE_ANALYSIS.md) and [equivalence](MODEL_STRENGTHENING.md). All experimental versions use the same independent validator. The v1 development figures below are historical.

# Phase 7 development verification

Use the [commands](VERIFICATION.md) from backend. Experiments write JSON alongside scripts. Environment was Python 3.12.6, OR-Tools 9.14.6206, Windows 11 build 26300, Intel Core i5-1235U. Context includes both lock hashes, model version, generator and enrichment profile. These tests assess a synthetic, restricted model and have no railway certification meaning.

## Independently known references

optimization_exact.py fixes expected costs before calling the cold solver. The tiny A-B-C corridor has 5 s minimum dwells, two 10 s traversals, scheduled arrival 30 s after release and increasing weights 1, 2, 3. For common-direction precedence enumerate every first-block order independently, take earliest starts with the given separation and mirror that order on the second identical block. The first block is a lower bound and mirroring attains it. Independent tracks and the uncontested opposing pass meet schedules. Incompatible parallel movements need duration plus clearance separation, optimally delaying the lighter train. A capacity-one middle station gives delays 0, 5 and 10 in descending weight order. Capacity two delays only the lightest train by 5.

For single-train closure cases the earliest legal contiguous interval gives each optimum. The short weather window makes waiting 3 seconds preferable to a 10-second slowdown. The compounded restriction takes 25 seconds rather than the nominal 10. Overlapping closures end at second 14, delaying entry by 9. An available alternative loop retains zero delay. The historical train clears at 15, imposing earliest entry 22 against a request at 20 for weight two. On-time intermediate histories admit zero delay. A full-window block closure admits no traversal. All 41 feasible cases reached zero-gap OPTIMAL and independent VALID. One closed-block case returned INFEASIBLE. No mismatch across 42 cases. See optimization_exact.json.

## Development workload

optimization_verify.json covers corridor-1 research-1 seeds 20000 through 20059, disjoint from baseline and future reserved seeds. Four initialization rounds, three release rounds and three active-hold rounds across all six families give 24 initial and 36 intermediate snapshots. Inputs and scope were checked before and after each run. All five conventional references were evaluated for each case. Each main run uses BEST hints, one worker, seed 42, 0.5 wall seconds and 0.1 deterministic units. The fixed-hint probe and generating baselines add preparation cost. The first development attempt stopped on an incorrect extraction variable reference. It was corrected and all cases rerun.

All 60 raw results were FEASIBLE and independently VALID with zero fallback selections. No optimality proof on this workload. Mean weighted cost 491323.68, lower bound 20821.42, mean relative gap 96.18 percent. Mean main solve time 0.4995 seconds, first incumbent 0.0176, preparation 0.7988, construction including hint check 0.1969, extraction 0.0090, validation 0.0176 and total 1.5272 seconds. 59 terminations were consistent with wall limits and one was classified SEARCH_STOPPED. Each family had ten raw valid full schedules.

| Family | Mean cost | Mean bound | Mean gap percent |
| --- | ---: | ---: | ---: |
| Normal | 513764.3 | 3815.5 | 99.26 |
| Single | 435197.7 | 11663.8 | 97.17 |
| Compound | 580671.6 | 31394.3 | 94.50 |
| Congestion | 453590.7 | 12691.2 | 97.12 |
| Opposing | 338845.8 | 3772.4 | 98.89 |
| Maintenance | 625872.0 | 61591.3 | 90.16 |

Each conventional comparison uses 60 matching full rosters. Lower weighted delay wins. Percentages are the mean of per-case savings divided by the positive reference value.

| Reference | Mean weighted seconds | Raw wins / ties / losses | Mean saving percent |
| --- | ---: | ---: | ---: |
| FCFS | 635532.85 | 60 / 0 / 0 | 21.47 |
| STATIC | 524040.33 | 52 / 8 / 0 | 5.90 |
| EDD | 515968.40 | 54 / 6 / 0 | 5.33 |
| DELAY | 662988.63 | 60 / 0 / 0 | 25.93 |
| AGING | 629419.62 | 60 / 0 / 0 | 21.20 |

Against the minimum conventional cost per scenario the raw candidate improved 46 and tied 14. This includes baseline assistance. No statistical significance or held-out generalization is inferred.

## Matched hints

Indices 0, 1, 2, 9, 10 and 11 use the same main budget and constraints for each mode. BEST reuses its main run. Each cold UNKNOWN selected a validated fallback. No cold objective or gap is reported. All hinted raw incumbents were independently valid. A worse raw objective triggered separate fallback selection in six hinted runs.

| Mode | Native outcomes | First feasible ms | Mean raw cost | Bound | Gap percent | Wall ms | Fallback |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| COLD | 6 UNKNOWN | - | - | - | - | 500.1 | 6 |
| EDD | 6 FEASIBLE | 41.3 | 541487.67 | 20885.33 | 96.48 | 498.2 | 2 |
| STATIC | 6 FEASIBLE | 36.4 | 554685.67 | 20885.33 | 96.57 | 501.6 | 4 |
| BEST | 6 FEASIBLE | 30.7 | 525420.50 | 20885.33 | 96.40 | 501.9 | 0 |

## Scaling and repeatability

optimization_scale.json uses shared blocks with 40-second or simultaneous releases, one cold worker, 0.6 seconds and 0.1 deterministic units. The isolated model timing excludes baseline generation. Peak bytes measure a separate Python construction pass only. Native OR-Tools memory is unmeasured. Host contention and wall limits can change results. All six incumbents validated and matched solver cost. Four UNKNOWN outcomes have no candidate. Times in milliseconds.

| Trains | Contended | Variables | Bool | Intervals | Constraints | Build | Solve | Extract | Validate | Native | Cost | Bound | Python peak bytes |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 10 | False | 290 | 140 | 50 | 445 | 9.63 | 11.72 | 0.9 | 2.33 | OPTIMAL | 0 | 0.0 | 154290 |
| 10 | True | 290 | 140 | 50 | 445 | 10.6 | 289.32 | 0.83 | 1.58 | FEASIBLE | 876 | 24.0 | 154447 |
| 20 | False | 780 | 480 | 100 | 1285 | 28.4 | 97.49 | 1.7 | 3.77 | OPTIMAL | 0 | 0.0 | 399789 |
| 20 | True | 780 | 480 | 100 | 1285 | 31.33 | 581.63 | 2.99 | 3.3 | FEASIBLE | 5256 | 0.0 | 401332 |
| 50 | False | 3450 | 2700 | 250 | 6205 | 125.19 | 602.32 | 10.55 | 17.4 | FEASIBLE | 156052 | 0.0 | 1621956 |
| 50 | True | 3450 | 2700 | 250 | 6205 | 202.27 | 601.68 | 2.87 | 11.55 | FEASIBLE | 36012 | 0.0 | 1621924 |
| 100 | False | 11900 | 10400 | 500 | 22405 | 477.67 | 603.5 | - | - | UNKNOWN | - | - | 5375564 |
| 100 | True | 11900 | 10400 | 500 | 22405 | 578.1 | 605.07 | - | - | UNKNOWN | - | - | 5375932 |
| 200 | False | 43800 | 40800 | 1000 | 84805 | 1926.89 | 612.13 | - | - | UNKNOWN | - | - | 19363308 |
| 200 | True | 43800 | 40800 | 1000 | 84805 | 2798.23 | 612.49 | - | - | UNKNOWN | - | - | 19363276 |

Two additional matched pairs on seeds 20000 and 20007 used a single worker with a 3 s ceiling and 0.005 deterministic budget. Each pair matched serialized model, plan, objective, verdict and validation record. Raw objectives were 519622 and 375358 respectively. A different budget can return different incumbents. No deterministic multi-worker behaviour is claimed.
