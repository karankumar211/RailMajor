# Independent objective evaluation

backend/app/services/validation/objective.py computes metrics separately from hard assessment. All time quantities are seconds except throughput. For completed trains take actual destination arrival if available, otherwise proposed destination entry. Keep scheduled, actual and proposed fields distinct. A proposed arrival is a forecast.

For train i let delay be max(0, arrival minus scheduled destination arrival). Early arrival earns no credit. total_delay sums delays. weighted_delay sums delay times the canonical priority weight. maximum_delay and mean_delay use this same completed cohort. Delay aggregates are null when no completed arrival is available.

completed counts terminal trains and claimed completions with destination evidence clearing within the window. deferred counts explicit deferrals. unfinished lists outstanding train IDs including omissions. throughput_per_hour equals 3600 times new completions divided by assessed seconds. total_holding sums explicit holds clipped to the window. maximum_holding is the longest individual clipped hold.

Use full_scope only alongside complete validation. Do not compare completed-subset delay to a complete journey objective. Any unfinished or missing train prevents a complete score. Invalid plan metrics are diagnostic only. Future ranking must gate on fresh validation and account for outstanding obligations before comparing delay. No inferred passenger totals or hidden weights enter any calculation. Supplied numeric metrics use the exact output field names. Unsupported or unequal values produce soft OBJECTIVE_MISMATCH diagnostics.

## Dispatch comparison

The dispatcher uses Phase 5 metrics without altering weights. Compare matched complete rosters. P95 is the nearest rank ceiling of 0.95 times completed count. Delay by canonical class uses mean and maximum of completed destination delays. Wait is grant second minus outstanding request second for each successful admission or movement. Class and overall waiting summaries use those grants as denominators. Resource utilization is the sum of clipped occupied seconds divided by nominal capacity times window duration, per used resource. The aggregate averages used resource fractions. Locks use their recorded interval. This proxy includes scheduled commitments and excludes capacity lost to restrictions from the numerator. It does not measure live traffic.

Decision count counts grants. Search attempts count interval probes including dry runs. Rejections count blocked bundles. Stall count counts constructions with STALLED. Runtime uses perf_counter in ms. See [paired results](BASELINE_BENCHMARK.md).

## Phase 7

CP-SAT minimizes canonical nonnegative weighted destination delay only, with completed historical costs fixed. No secondary weighting. Independent Phase 5 metrics must match. Class waiting in optimizer evidence is clipped explicit hold time per train, distinct from dispatcher request wait. Rolling CP-SAT is unsupported. See [formulation](CP_SAT_MATHEMATICAL_MODEL.md).
