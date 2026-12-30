# Phase 14 completion report | Synthetic maintenance

[Architecture and formulas](MAINTENANCE_ARCHITECTURE.md) | [Controller API](MAINTENANCE_API.md) | [Reproduction](MAINTENANCE_REPRODUCIBILITY.md) | [Matched rows](../backend/experiments/phase14/comparison.csv) | [Statistics](../backend/experiments/phase14/summary.json)

24 matched cases (26100 through 26123), 20 trains each, four cases per family, 12 single-job and 12 two-job programs. Renewal closes BLK_GZB_ALJN_DN for 1800 or 2400 seconds between 1200 and 18000 with priority 3. Inspection closes BLK_ALJN_HRS_DN for 1500 seconds between 2400 and 21000 with priority 2. All methods keep existing disruptions. The reference omits new requests and is ineligible.

| Method | Mean J (priority-s) | Mean T (s) | Mean additional J | Changed trains | Mean s | Median CP gap |
|---|---:|---:|---:|---:|---:|---:|
| Reference |534220.46|222567.42| - | - |1.306|99.04%|
| Fixed midpoint |572693.83|238951.92|38473.38|9.42|2.622|95.00%|
| Early |562461.71|233340.04|28241.25|10.67|2.604|94.84%|
| Low demand |551754.04|229977.75|17533.58|7.71|2.624|96.14%|
| Bounded search |539587.13|226415.29|5366.67|7.42|9.092|96.42%|

Each work policy succeeded on 24/24, fulfilled 36/36 jobs and completed 480/480 trains at 0.833 trains/hour over 24 h. Zero formal failures. Of 144 placement attempts, 138 unique tuples passed evaluation. All 24 cases returned three options. Winners used EDD 16 times and CP eight times. CP attempts on reported rows were FEASIBLE. The gap measures uncertainty in the fixed-placement train solve and cannot certify the selected portfolio or global joint cost.

| Comparator | Search wins / ties / losses | Mean J saved | Relative | Paired bootstrap 95% interval for mean saving |
|---|---:|---:|---:|---:|
| Fixed |22 / 2 / 0|33106.71|5.78%|25499.60 to 41430.57|
| Early |17 / 7 / 0|22874.58|4.07%|15411.55 to 30957.98|
| Low demand |11 / 13 / 0|12166.92|2.21%|4677.16 to 21172.72|

Saving = mean(J_comparator - J_search), divided by mean comparator J for percentage. Percentile intervals use 4000 scenario resamples with seed 42. Search includes comparator tuples, so zero losses follow from selection. Its extra compute buys more samples. Five selected schedules beat the bounded reference, which indicates imperfect incumbents and cannot establish causal benefits of closures. Standalone timing charges reference, placement and schedule cost even for a shared tuple. Portfolio timing uses elapsed time with reuse.

![Mean weighted delay](../backend/experiments/phase14/charts/weighted.png)
![New maintenance windows](../backend/experiments/phase14/charts/timeline_26101.png)

In 26101 the selected intervals are [11200,13000) for renewal and [13800,15300) for inspection. The [second timeline](../backend/experiments/phase14/charts/timeline_26111.svg) also shows only new work.

Mean selected J by family was 623696.75 compound, 479089.75 congestion, 654253.25 maintenance, 544026.75 normal, 376330.25 opposing and 560126 single. One-job and two-job means were 544147.17 and 535027.08 on different cases. Neither comparison isolates a treatment effect.

| Class | Trains | Mean delay s | p95 s |
|---|---:|---:|---:|
| Express |192|13005.71|19616.35|
| Freight |96|17027.61|27858.00|
| Passenger |96|7212.13|19233.00|
| Rajdhani |96|6352.67|12565.75|

Freight bears the highest delay. Priority-weighted minimization has no fairness guarantee. No class parity constraint or real network calibration was assumed. The sample is small, with two block targets. Reduced capacity was verified separately on a three-place platform restricted to one for 15 seconds (three returned options). Two separate challenges, a collision with a fixed restriction and overlapping compulsory jobs, proved infeasible with zero options. These checks are outside all averages.

[All ten chart pairs](../backend/experiments/phase14/charts) cover two timelines, weighted and total delay, additional cost, runtime, family, job count, class and changed trains. [Challenge outcomes](../backend/experiments/phase14/challenges.json) and per-case traces retain exceptions and solver evidence.
