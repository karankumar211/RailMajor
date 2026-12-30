# Seed ledger

Inclusive intervals from seed_partitions.json. Phase 6 already protects 50000 and higher for future evaluation. That protection remains, with 90000 through 90599 explicitly assigned to Phase 17. No Phase 17 instances were generated.

| Purpose | Interval |
|---|---|
| Legacy and regression reserve, stress uses 0 through 999 | 0-9999 |
| Phase 6 | 10000-10203 |
| Phase 7 reused for pilot | 20000-20059 |
| Additional pilot | 24000-24059 |
| Formal | 30000-30599 |
| Robustness only | 31020-31079 |
| Simulation development | 32000-32999 |
| Future training | 33000-44999 |
| Future validation | 45000-49999 |
| Final evaluation | 90000-90599 |

Scale indices 0 through 29 identify constructed miniature workloads. They are not generator seed draws. Solvers and the bootstrap have independent algorithmic RNG seed 42.

history.py regenerates the historical stress, baseline, development and tuning ranges with their own family offsets. The operational signature hashes releases, timetable, delays, ordered route and class data, resource attributes, disruption targets by structural ordinal, parameters, capacity, timetable spacing, first-half-hour release count, direction, duration, intensity and maintenance timing. It excludes scenario seed, event IDs and family name. Compare signatures across cohorts and separately count distinct axes. A different release jitter can make a signature unique. This alone gives no evidence of broad structural variety. The robustness cohort varies headway to 90 s, spacing to 460 s and block speed to 110 km/h.
