# Scenario partitions

All intervals inclusive. Jobs cycle families in canonical order from the start of each partition. Row data never determine assignment. Reserve 32000-32999 for simulator development, 33000-44999 for training, 45000-47999 for selection, 48000-48999 for calibration and 49000-49999 for locked testing and explicitly separate robustness probes. Phase 17 seeds 90000-90599 were not generated.

| Cohort | Actual scenario seeds | Cases | Movements per task |
|---|---|---:|---:|
| Development pilot |32940-32945|6|772|
| Train |33000-33299|300|38600|
| Validation |45000-45059|60|7720|
| Calibration |48000-48059|60|7720|
| Locked test |49000-49119|120|15440|
| Wide jitter |49500-49523|24|3088|
| Infrastructure shift |49620-49643|24|3088|

One initialized episode per scenario controls laptop cost. At zero-based partition index n, policy index is (floor(n/6)+n mod 6) mod 5 in Phase 6 order. Each primary cohort is balanced across all six families and five policies. Regime index is (floor(n/6)+2 times (n mod 6)) mod 5. Regime zero is deterministic except in the wide probe, one adds a surprise closure, others use standard jitter. This deterministic allocation can associate policy and uncertainty through the family template. No causal policy comparison is intended. Uncertainty seeds equal 10000000 plus scenario seed.

All 588 nonpilot episodes completed with zero excluded labels or monitor findings. Operational signatures from Phase 8 axes exclude scenario seed and storage ID and check releases, timetable, effects, physical resources, routes, traffic and class data. The 588 signatures were unique against one another and the indexed Phase 8 formal, robustness and Phase 9 signatures. Uniqueness does not remove template dependence.
