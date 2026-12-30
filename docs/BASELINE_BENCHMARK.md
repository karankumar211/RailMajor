# Phase 6 baseline verification

Use the [reproduction commands](VERIFICATION.md) in backend. All parameters are synthetic. Development fixtures use the validation_cases miniature topology and corridor seed 42. Benchmark seeds 10000 through 10203 are separate. Reserve seeds 50000 and higher for future held-out evaluation. No learning or coefficient tuning occurred.

## Development fixtures

dispatch_fixtures.json records 56 predeclared templates times five policies. All 280 outcomes matched. There were 41 complete templates including all six corridor families, four rolling, five unsupported, five stalled and one timeout per policy. Scenarios include shared and independent blocks, loops, junctions, restrictions, active and terminal states. An early run classified the five permanent closure cases as horizon limited. The final scheduler reports a full scenario stall when no movement remains before the end. This is a heuristic outcome.

## Paired experiment

baseline_dispatch_benchmark.json stores per-assessment metrics, decisions counts, resource utilization, fingerprints, diagnostics, timing, limits and paired statistics. corridor-1 with research-1 and the default ranking coefficients was used for all 204 scenarios. Cycle the six families in schema order and rotate four six-case blocks through full initialization, full release, rolling initialization and rolling active hold. Full ends at 86400 s and rolling at 28800 s. Every policy shares the same input snapshot, history and limits per seed. There are 510 intermediate and 510 initial assessments.

All 1020 attempts returned independently VALID results. 540 were complete and 480 horizon limited. No timeout, stall, unsupported input, invalidity, indeterminate verdict or unexpected error occurred in this paired workload. No attempt was discarded. Only 108 of 204 scenarios enter full delay comparisons, representing every full-window scenario. Each rolling policy assessed 1920 trains across 96 scenarios. All rolling outputs are withheld for future work. Full completion is 52.94 percent of all attempts. This is a designed mixture of window lengths.

| Policy | Mean weighted seconds | Median | Population SD | P95 | Mean total seconds | Mean maximum seconds | Mean hold seconds | Rolling completed / unfinished |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FCFS | 640156.2 | 669459.0 | 134508.2 | 847522 | 238496.9 | 28062.3 | 147092.6 | 1043 / 877 |
| STATIC | 537147.7 | 560101.5 | 120240.6 | 723400 | 217891 | 24743.5 | 133596.4 | 1204 / 716 |
| EDD | 528749.8 | 520074.5 | 96222.7 | 692505 | 221612.2 | 23824.3 | 146422.2 | 1180 / 740 |
| DELAY | 670007.7 | 646715.0 | 126086.4 | 841409 | 242943.8 | 34042.2 | 166112.8 | 1169 / 751 |
| AGING | 636352.5 | 637871.0 | 131753.8 | 835915 | 241682.0 | 26389.1 | 148525.4 | 1033 / 887 |

### Full paired comparisons against FCFS

W/T/L is the named alternative's count of lower, equal or higher weighted delay. Signed savings are FCFS minus alternative. Mean percentages use per-pair FCFS denominators above zero. The JSON includes all ten policy pairs for each of four objectives, absolute differences and distributions. No significance claim is made.

| Alternative | W/T/L | Mean signed savings | Mean absolute difference | Mean percentage saving |
| --- | ---: | ---: | ---: | ---: |
| STATIC | 86/0/22 | 103008.51 | 110136.69 | 14.640% |
| EDD | 108/0/0 | 111406.37 | 111406.37 | 15.896% |
| DELAY | 17/0/91 | -29851.54 | 91773.07 | -6.328% |
| AGING | 46/0/62 | 3803.71 | 29044.79 | 0.401% |

### Family outcomes

Each cell gives mean full weighted delay in seconds over 18 complete scenarios followed by rolling completed trains out of 320. Each family has 34 paired scenarios. EDD led mean weighted and maximum delay overall. STATIC led mean total delay, holding and rolling completion. All five completed the full roster for each full scenario. Do not compare rolling delay across unequal completed cohorts.

| Family | FCFS | STATIC | EDD | DELAY | AGING |
| --- | ---: | ---: | ---: | ---: | ---: |
| normal | 541076 / 192 | 560055 / 208 | 519812 / 208 | 635172 / 192 | 574181 / 176 |
| single | 589711 / 182 | 488987 / 206 | 475266 / 208 | 660077 / 192 | 557277 / 168 |
| compound | 750573 / 147 | 642051 / 171 | 631917 / 175 | 820911 / 189 | 735163 / 146 |
| congestion | 820960 / 154 | 486810 / 219 | 525172 / 205 | 641385 / 196 | 807810 / 159 |
| opposing | 436043 / 208 | 364470 / 240 | 391023 / 224 | 472529 / 208 | 427145 / 240 |
| maintenance | 702574 / 160 | 680513 / 160 | 629309 / 160 | 789973 / 192 | 716539 / 144 |

## Determinism and scaling

dispatch_repeat.json records 12 inputs (indices 0-5 and 18-23), all five policies in fresh processes under PYTHONHASHSEED 1, 42 and 777. The 120 comparisons to the first process matched candidate fingerprints, decisions, reservations, validation verdicts and objective metrics. Input bytes and journal representations were checked for mutation. Scenario identities and fingerprints were checked for leakage. Runtime is excluded.

dispatch_scale.json contains three timed passes per workload and a separate tracemalloc allocation peak. Windows 11, Intel Core i5-1235U, 12 logical processors, Python 3.12.6. Sparse uses 40 s spacing and shared blocks. Dense starts simultaneous trains on parallel blocks sharing station and compatible junction capacity. Each of the 50 combinations completed the entire roster with VALID. Columns give the median across five policy medians in ms and maximum Python peak bytes. Reservation time is nested inside movement lookahead. Total includes history and report overhead. Runs shared the host with other verification work. These are local measurements only.

| Trains | Dense | Construction | Reservation | Ranking | Lookahead | Validation | Total | Peak bytes | Event passes | Probes |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | False | 2.75 | 0.66 | 0.14 | 0.93 | 2.19 | 5.06 | 178278 | 59 | 110 |
| 10 | True | 3.4 | 0.81 | 0.06 | 1.06 | 2.9 | 6.6 | 229501 | 5 | 120 |
| 20 | False | 6.81 | 2.37 | 0.32 | 3.04 | 4.06 | 11.15 | 354372 | 119 | 220 |
| 20 | True | 7.4 | 2.81 | 0.11 | 3.33 | 5.99 | 13.5 | 443415 | 5 | 240 |
| 50 | False | 22.87 | 12.42 | 0.87 | 13.77 | 10.12 | 33.99 | 884531 | 299 | 550 |
| 50 | True | 34.95 | 19.55 | 0.36 | 21.66 | 18.98 | 54.34 | 1120299 | 5 | 600 |
| 100 | False | 93.98 | 64.91 | 3.38 | 69.41 | 39.2 | 134.94 | 1757593 | 599 | 1100 |
| 100 | True | 98.67 | 72.2 | 0.67 | 76.49 | 37.27 | 139.94 | 2363432 | 5 | 1200 |
| 200 | False | 444.97 | 335.24 | 13.4 | 349.92 | 142.52 | 608.58 | 3507381 | 1199 | 2200 |
| 200 | True | 439.6 | 358.19 | 1.83 | 372.18 | 116.9 | 573.44 | 4905787 | 5 | 2400 |
