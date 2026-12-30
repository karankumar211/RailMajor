# Phase 4 verification measurements

Python 3.12.6 on Windows. Reproduce with [verification commands](VERIFICATION.md). JSON files in backend/experiments retain unrounded seconds, counters and fixture evidence. Runtime varies with host load.

## Full demand

conflict_detection_stress.json records seeds 0 through 999, cycling normal, single, compound, congestion (167 each), opposing and maintenance (166 each). Initialize at time zero, use the whole scenario horizon, check train coverage and total route leg count, compare full findings against exhaustive search, repeat detection and graph serialization, inspect keyed participants and attributes, check scenario IDs and compare snapshot bytes.

1,000 attempted and evaluated, 20,000 trains, 257,352 intervals and 153,592 projected findings in 58.396 s. Zero differential mismatches, lost graph evidence, repeat mismatches, scenario leaks, mutations or unexpected failures. The 2,000 MISSING_JUNCTION_MOVEMENTS diagnostics prevent a junction clearance conclusion.

| Finding | Count |
| --- | ---: |
| SAME_DIRECTION_OCCUPANCY | 119334 |
| HEADWAY | 16364 |
| PLATFORM_CAPACITY | 11797 |
| LOOP_CAPACITY | 3725 |
| MAINTENANCE_WINDOW | 1162 |
| CAPACITY_REDUCTION | 878 |
| OPPOSING_DIRECTION | 332 |

| Full detection in ms including projection and report, excluding external graph serialization | Mean | P50 | P95 | P99 |
| --- | ---: | ---: | ---: | ---: |
| Sweep | 15.918 | 14.535 | 24.235 | 34.477 |
| Reference | 16.762 | 15.447 | 25.794 | 32.809 |

Ten separately labelled interval fixtures included five clear cases and five expected violations. All five matched kind, time bounds and participants with zero misses or extras. Generated scenarios are unlabelled. Shared assumptions and projection can produce shared errors. No real-world accuracy estimate follows.

## Interval scaling

conflict_scale.json records one timed scan per algorithm per workload. Inputs are prebuilt uses so projection is inapplicable. Seven exclusive blocks and one capacity-three platform share staggered arrivals every ten seconds per resource. Platform capacity drops to one in [30,230). Sparse uses last nine seconds, dense uses 95. Scan includes primitive finding construction and ordering. Sparse runs show no-output cost. Dense times include evidence generation. Both exclude report enrichment and graph processing. Peak Python allocation bytes come from a separate tracemalloc sweep pass and exclude resident input allocations and native process memory. All ten comparisons matched.

| Uses | Sparse ms sweep / ref | Sparse peak bytes | Dense ms sweep / ref | Dense peak bytes | Dense findings |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 0.51 / 0.72 | 8816 | 3.40 / 4.23 | 260744 | 174 |
| 500 | 2.00 / 10.11 | 27984 | 22.70 / 33.38 | 2410560 | 972 |
| 1000 | 3.85 / 31.67 | 55632 | 63.74 / 83.16 | 5300240 | 1972 |
| 5000 | 20.85 / 739.73 | 659728 | 297.15 / 1003.25 | 30695120 | 9972 |
| 10000 | 57.61 / 2928.81 | 1607176 | 619.36 / 5226.94 | 62980752 | 19972 |

## Future research coverage

Timetables and releases vary. Infrastructure and disruption sites remain fixed within families. Preserve schema 2.0 samples. In a future separately versioned generator stratify by topology size, train count and class mix, disruption location, maintenance duration, resource capacity and opposing traffic density. Store seeds and fingerprints, hold out entire topologies and independently label challenging boundaries before model evaluation. No training dataset was produced.
