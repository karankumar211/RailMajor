# Controlled optimization study

See [protocol](BENCHMARK_PROTOCOL.md) and [statistical method](STATISTICAL_METHODOLOGY.md). Times are seconds. Costs are weighted seconds. Delay and holding are seconds. Dashes indicate no observations. Averages are conditional on available observations. All primary cases use complete matching rosters of 20 trains.

## Raw, conventional and selected tracks

| Arm | Valid | N | cost | total_delay | mean_delay | maximum_delay | total_holding | throughput_per_hour |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AGING | 600 | 600 | 6.339e+05 | 2.4249e+05 | 12125 | 26557 | 1.4672e+05 | 0.83763 |
| BEST | 600 | 600 | 5.0802e+05 | 2.1745e+05 | 10872 | 23917 | 1.3841e+05 | 0.83763 |
| Cold | 0 | 600 | - | - | - | - | - | - |
| DELAY | 600 | 600 | 6.7389e+05 | 2.4541e+05 | 12270 | 34017 | 1.6485e+05 | 0.83763 |
| EDD | 600 | 600 | 5.2527e+05 | 2.2195e+05 | 11098 | 23940 | 1.4324e+05 | 0.83763 |
| FCFS | 600 | 600 | 6.4202e+05 | 2.4075e+05 | 12037 | 27853 | 1.4595e+05 | 0.83763 |
| Portfolio | 600 | 600 | 5.0849e+05 | 2.1717e+05 | 10858 | 23906 | 1.3929e+05 | 0.83763 |
| Reference | 600 | 600 | 5.0849e+05 | 2.1717e+05 | 10858 | 23906 | 1.3929e+05 | 0.83763 |
| STATIC | 600 | 600 | 5.2842e+05 | 2.1766e+05 | 10883 | 24714 | 1.3122e+05 | 0.83763 |
| System | 600 | 600 | 5.0802e+05 | 2.1745e+05 | 10872 | 23917 | 1.3841e+05 | 0.83763 |

Portfolio winner counts {'DELAY': 2, 'EDD': 299, 'STATIC': 299}. Reference is v1 BEST. BEST is v2. System includes verified fallback.

| Arm | Status | Fallback | Mean s | Median | P95 | P99 |
| --- | --- | --- | --- | --- | --- | --- |
| AGING | {'COMPLETE': 600} | 0 | 0.32068 | 0.30998 | 0.52623 | 0.61976 |
| BEST | {'FEASIBLE': 600} | 0 | 2.0688 | 1.9868 | 3.2137 | 3.7892 |
| Cold | {'UNKNOWN': 600} | 600 | 0.53866 | 0.52221 | 0.84924 | 1.0111 |
| DELAY | {'COMPLETE': 600} | 0 | 0.30687 | 0.28981 | 0.51476 | 0.64588 |
| EDD | {'COMPLETE': 600} | 0 | 0.30153 | 0.29407 | 0.46012 | 0.53465 |
| FCFS | {'COMPLETE': 600} | 0 | 0.30499 | 0.29154 | 0.46537 | 0.5967 |
| Portfolio | {'COMPLETE': 600} | 0 | 1.4264 | 1.3899 | 2.1367 | 2.5825 |
| Reference | {'FEASIBLE': 600} | 0 | 2.2428 | 2.194 | 3.3116 | 3.6871 |
| STATIC | {'COMPLETE': 600} | 0 | 0.28441 | 0.27372 | 0.43399 | 0.51697 |
| System | {'FEASIBLE': 600} | 0 | 2.0688 | 1.9868 | 3.2137 | 3.7892 |

## BEST paired differences

| Baseline | Pairs | W/T/L | Mean | Median | Mean % | Median % | Ratio % | Effect | 95% CI mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AGING | 600 | 600/0/0 | 1.2588e+05 | 87223 | 19.109 | 15.051 | 19.857 | 1 | ['1.1871e+05', '1.3357e+05'] |
| DELAY | 600 | 600/0/0 | 1.6587e+05 | 1.2615e+05 | 24.278 | 20.354 | 24.613 | 1 | ['1.5944e+05', '1.726e+05'] |
| EDD | 600 | 304/296/0 | 17245 | 4977 | 3.6569 | 0.91528 | 3.2831 | 0.50667 | ['15584', '18940'] |
| FCFS | 600 | 600/0/0 | 1.34e+05 | 73264 | 19.687 | 16.789 | 20.872 | 1 | ['1.2548e+05', '1.4308e+05'] |
| Portfolio | 600 | 112/488/0 | 466.59 | 0 | 0.12568 | 0 | 0.09176 | 0.18667 | ['368.83', '574.56'] |
| Reference | 600 | 112/488/0 | 466.59 | 0 | 0.12568 | 0 | 0.09176 | 0.18667 | ['368.83', '574.56'] |
| STATIC | 600 | 408/192/0 | 20397 | 6564 | 3.356 | 1.8678 | 3.86 | 0.68 | ['18739', '22045'] |

| Group | N | vs EDD % | vs Static % | vs Portfolio % | vs Reference % |
| --- | --- | --- | --- | --- | --- |
| compound | 100 | 2.2516 | 2.4675 | 0 | 0 |
| congestion | 100 | 8.085 | 0.46469 | 0.06794 | 0.06794 |
| initial | 240 | 2.1274 | 4.4531 | 0.097031 | 0.097031 |
| intermediate | 360 | 4.6765 | 2.6246 | 0.14478 | 0.14478 |
| maintenance | 100 | 0.30367 | 6.7714 | 0 | 0 |
| normal | 100 | 0.60183 | 6.47 | 0 | 0 |
| opposing | 100 | 7.9971 | 0.68614 | 0.68614 | 0.68614 |
| single | 100 | 2.7021 | 3.2762 | 0 | 0 |

## Preregistered directions in the local manifest

| Test | Pairs | Mean | 95% CI mean | Effect | 95% CI effect | P | Holm | Supported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 600 | 17245 | ['15584', '18940'] | 0.50667 | ['0.46667', '0.54667'] | 3.0682e-92 | 1.2273e-91 | True |
| H2 | 600 | 20397 | ['18739', '22045'] | 0.68 | ['0.64167', '0.71667'] | 1.5127e-123 | 7.5637e-123 | True |
| H3 | 600 | 466.59 | ['368.83', '574.56'] | 0.18667 | ['0.15833', '0.21833'] | 1.9259e-34 | 5.7778e-34 | True |
| H4 | 60 | 1 | ['1', '1'] | 1 | ['1', '1'] | 8.6736e-19 | 1.7347e-18 | True |
| H5 | 600 | 1.434e+05 | ['1.4054e+05', '1.4629e+05'] | 1 | ['1', '1'] | 2.4099e-181 | 1.446e-180 | True |
| H6 | 60 | 27102 | ['17622', '37453'] | 0.48333 | ['0.35', '0.6'] | 1.8626e-09 | 1.8626e-09 | True |

H4 uses availability differences. H5 uses bound differences. Other directions use weighted seconds. Intervals are marginal.

## Solver evidence

| Arm | Valid | N | build | verification | wall | first | reported_bound | lower | relative_gap | certified_gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | 600 | 600 | 0.38483 | 0.047557 | 0.28486 | 0.031421 | 30224 | 0 | 0.95017 | 0.95017 |
| BEST | 600 | 600 | 0.30093 | 0.038646 | 0.20952 | 0.026058 | 30021 | 1.7363e+05 | 0.95065 | 0.65363 |
| Cold | 0 | 600 | 0.27418 | 1.5715e-06 | 0.20758 | - | 30021 | 1.7363e+05 | - | - |

## Wall sensitivity

| Arm | Valid | N | wall | first | cost | reported_bound | absolute_gap | relative_gap | raw_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.5 | 60 | 60 | 0.49939 | 0.026092 | 5.1169e+05 | 30197 | 4.815e+05 | 0.95045 | 2.3667 |
| 1 | 60 | 60 | 0.99989 | 0.025333 | 5.0981e+05 | 30197 | 4.7961e+05 | 0.95028 | 2.8573 |
| 2 | 60 | 60 | 1.9985 | 0.025822 | 5.0176e+05 | 30197 | 4.7157e+05 | 0.94944 | 3.8609 |
| 5 | 60 | 60 | 4.9968 | 0.025953 | 4.9324e+05 | 30197 | 4.6304e+05 | 0.94827 | 6.8673 |
| 10 | 60 | 60 | 9.996 | 0.025331 | 4.8459e+05 | 30198 | 4.5439e+05 | 0.94683 | 11.853 |

Trajectories {'flat': 31, 'nonincreasing': 29}. Termination by arm {'0.5': {'SEARCH_STOPPED': 7, 'TIME_LIMIT': 53}, '1': {'SEARCH_STOPPED': 2, 'TIME_LIMIT': 58}, '10': {'TIME_LIMIT': 60}, '2': {'TIME_LIMIT': 60}, '5': {'TIME_LIMIT': 60}}.

## Offline scale

Suffix 0 means contended and 40 means sparse. Memory columns are maximum bytes over three jobs.

| Size-spacing | Cold valid | Warm valid | Warm status | Variables | Constraints | Build | Search | Total | Python | Process |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10-0 | 3 | 3 | {'FEASIBLE': 3} | 200 | 286 | 0.040322 | 0.059379 | 0.13812 | 270664 | 152702976 |
| 10-40 | 3 | 3 | {'OPTIMAL': 3} | 200 | 286 | 0.024473 | 0.0024879 | 0.059434 | 274242 | 150405120 |
| 100-0 | 0 | 3 | {'FEASIBLE': 3} | 2000 | 2806 | 0.26865 | 0.088535 | 0.68194 | 1899763 | 153034752 |
| 100-40 | 3 | 3 | {'OPTIMAL': 3} | 2000 | 2806 | 0.35995 | 0.0276 | 0.78217 | 2570587 | 153186304 |
| 20-0 | 3 | 3 | {'FEASIBLE': 3} | 400 | 566 | 0.06748 | 0.059913 | 0.19387 | 525183 | 157159424 |
| 20-40 | 3 | 3 | {'OPTIMAL': 3} | 400 | 566 | 0.072493 | 0.0065331 | 0.16402 | 519556 | 153186304 |
| 200-0 | 0 | 3 | {'FEASIBLE': 3} | 4000 | 5606 | 0.77424 | 0.1723 | 1.787 | 5332723 | 155893760 |
| 200-40 | 3 | 3 | {'OPTIMAL': 3} | 4000 | 5606 | 0.76013 | 0.056955 | 1.6245 | 5098670 | 153186304 |
| 50-0 | 3 | 3 | {'FEASIBLE': 3} | 1000 | 1406 | 0.16929 | 0.074757 | 0.39486 | 1318749 | 157159424 |
| 50-40 | 3 | 3 | {'OPTIMAL': 3} | 1000 | 1406 | 0.16887 | 0.014628 | 0.33894 | 1290969 | 153186304 |

## Other assessments

At absolute 28800 s, 59 of 60 rolling portfolios produced valid assessments. Missing seeds [30042]. Totals among available cases include 777 completions, 0 deferred, 403 active, 403 boundary records and 403 unfinished obligations. Mean runtime 1.279 s. Full per-category coverage appears in rolling_fallback_results.jsonl.

Repeated-case mismatch counts across 30 per mode {'controlled': {}, 'wall': {}}. Empty maps mean no recorded mismatches.

Formal diversity {'distinct': {'capacity': 2, 'classes': 1, 'density': 2, 'directions': 1, 'duration': 192, 'initial_delays': 181, 'intensity': 4, 'locations': 4, 'maintenance': 2, 'parameters': 192, 'releases': 600, 'resources': 2, 'routes': 2, 'spacing': 600, 'timetable': 600}, 'families': {'compound': 100, 'congestion': 100, 'maintenance': 100, 'normal': 100, 'opposing': 100, 'single': 100}, 'n': 600, 'overlaps': {'baseline': 0, 'development': 0, 'legacy': 0, 'tuning': 0}, 'states': {'complete': 10, 'enter': 120, 'exit': 50, 'hold_start': 120, 'initialize': 240, 'release': 60}, 'unique': 600}. Separate robustness diversity {'distinct': {'capacity': 2, 'classes': 1, 'density': 2, 'directions': 1, 'duration': 21, 'initial_delays': 19, 'intensity': 4, 'locations': 4, 'maintenance': 2, 'parameters': 21, 'releases': 60, 'resources': 2, 'routes': 2, 'spacing': 60, 'timetable': 60}, 'families': {'compound': 10, 'congestion': 10, 'maintenance': 10, 'normal': 10, 'opposing': 10, 'single': 10}, 'n': 60, 'overlaps': {'baseline': 0, 'development': 0, 'legacy': 0, 'tuning': 0}, 'states': {'complete': 1, 'enter': 12, 'exit': 5, 'hold_start': 12, 'initialize': 24, 'release': 6}, 'unique': 60}. Cross-cohort matches 0. Robustness raw availability 60/60 and mean paired portfolio improvement 0.22172 percent.

See [fairness](FAIRNESS_ANALYSIS.md), [warm starts](WARM_START_ABLATION.md), [limitations](RESEARCH_LIMITATIONS.md) and [reproduction](BENCHMARK_REPRODUCIBILITY.md). Machine-readable results and 16 figure pairs are in backend/experiments/phase8.
