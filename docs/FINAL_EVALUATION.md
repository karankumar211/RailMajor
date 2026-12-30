# RailOpt AI | Final synthetic evaluation

Phase 17 examines planning on 600 held-out scenarios and execution in 72 separate simulator episodes.
The first-ranked hybrid plan reduced mean weighted delay by 3.06% against EDD
(395 wins, 205 ties, 0 losses). Against the budget-matched conventional search
the mean difference was 7,729.0 priority-seconds in the hybrid's favor
(95% paired interval 6,701.1 to 8,761.6).
These comparisons describe the frozen selection procedure. They cannot isolate the contribution of model training.

## Design and independence

The [protocol](../backend/experiments/phase17/freeze.json) records Python, SHA-256 of 1,480 files,
model weights, configurations, scientific code, the experiment drivers, pilot and evaluation sets.
No retraining or parameter search used final data. The development pilot used 28002 and 28003,
one worker, planning and six episodes per seed. Total times were 45.81 and 26.73 seconds.
Warm planning with controls took 9.24 seconds, suggesting about 92 serial minutes for 600 cases before contention.
Peak pilot worker memory was 422 MiB. Both pilot surprise fixed schedules stalled.

Official seeds 90000 through 90599 use family by seed modulo six, 100 per family, 20 trains each,
an initial journal event and a 86,400 s horizon. Each arm shares the same scenario, twin version,
policy and train roster. The [manifest](../backend/experiments/phase17/manifest.json) binds each input to its digests.
The [historical index](../backend/experiments/phase17/historical.json) covers 3,470 records including
Phases 8 through 14 manifests, earlier generator ranges and additional development cases in protocol.py.
Phase 15 and console fixtures reuse development scenarios. The Phase 8 axes digest includes release,
route, direction, class, capacity and disruption features, excluding scenario identifiers.
After the initial screen, a supplemental audit regenerated 1,264 overlapping historical records.
The original 10000 and 20000 series use loop index modulo six for family, unlike the wider seed-based
grid. The supplement uses those exact assignments and the unenriched 0 to 999 series.
There were zero seed or operational digest intersections with the final set and no within-set duplicates.
This screen depends on recorded partitions and these axes. Shared topology and generator rules remain.
Hand-crafted test fixtures and unrecorded runs cannot be exhaustively screened.

Five processes handled planning in 1,026 s of elapsed batch time. Simulation took 209 s and maintenance
61 s in overlapping runs. Checkpoints are atomic compressed JSON per seed, including errors.
The observer retains the original independent gate and ranking. Only the first ranked option contributes
to hybrid costs. Separate processes ran simulation, maintenance, replay and regression tests during parts of the run.
Windows wall times include contention and cold model imports.

![architecture](../backend/experiments/phase17/charts/01-architecture.png)

[Figure 1 in SVG](../backend/experiments/phase17/charts/01-architecture.svg)

## Objective and budget

For train $i$, arrival $a_i$, scheduled arrival $s_i$ and priority $w_i$,

$$d_i=\max(0,a_i-s_i),\qquad T=\sum_i d_i,\qquad W=\sum_i w_i d_i.$$

The independent validator supplies train arrivals, full-scope coverage, holding and costs.
Feasibility requires a bound snapshot and policy, route continuity, release, resource, headway,
platform, dwell and disruption constraints under the synthetic model. The portfolio minimizes $W$
over FCFS, static priority, earliest due date, most delayed first and dynamic aging.
The CP arm uses the best eligible conventional hint. GNN-CP and PPO-CP each solve from their own proposal.
MultiHint takes the minimum over the conventional portfolio and three solves from the first three distinct
ranked conventional schedules, cycling when necessary. Hybrid considers the five rules, CP,
both learned proposals and both assisted solutions. Identical schedules collapse before ranking.
The fixed tie order is EDD, STATIC, FCFS, AGING, DELAY, CP, GNN-CP, PPO-CP, GNN, PPO.
ETA estimates are explanatory. Learned outputs have no independent authority.

Each planning solve uses the Phase 8 Tight model, one worker, seed 42, a 2 s wall cap and
0.01 deterministic limit. Complete hints get a separate fixed-variable probe capped at 0.25 s.
A bounded feasible incumbent is eligible after validation. Optimality requires proof.
Reported relative gap is $(W-L)/|W|$ for positive incumbent cost and lower bound $L$.
Gaps refer to individual solves. They do not certify the portfolio or learned policy.

## Assessed plans

Costs are priority-seconds (W) and seconds (T). P95 and maximum pool individual train delays.
Holding is summed per schedule then averaged. Coverage counts completed trains out of 12,000.
Planned throughput divides completed trains by 24 h. Equal throughput follows from roster coverage.

| Arm | Valid | Trains | W-mean | W-median | T-mean | P95-s | Max-s | Hold-s | Trains/h |
|---|---|---|---|---|---|---|---|---|---|
| FCFS | 600 | 12000 | 642,346.410 | 641,630.500 | 236,708.723 | 25,303.050 | 37188 | 145,824.182 | 0.833 |
| STATIC | 600 | 12000 | 568,788.343 | 564,721.500 | 223,065.607 | 24,879.000 | 28244 | 135,481.058 | 0.833 |
| EDD | 600 | 12000 | 549,065.293 | 533,749.500 | 224,989.288 | 21,612.000 | 28244 | 150,166.223 | 0.833 |
| DELAY | 600 | 12000 | 656,937.870 | 641,392.500 | 239,624.608 | 31,621.100 | 40529 | 165,664.165 | 0.833 |
| AGING | 600 | 12000 | 650,229.568 | 655,703.000 | 243,051.385 | 25,577.000 | 34895 | 149,237.375 | 0.833 |
| Portfolio | 600 | 12000 | 540,605.468 | 533,458.000 | 222,780.847 | 21,610.050 | 28244 | 147,956.507 | 0.833 |
| CP | 599 | 11980 | 540,015.486 | 533,487.000 | 223,271.469 | 21,613.000 | 32198 | 145,935.209 | 0.833 |
| GNN-CP | 600 | 12000 | 605,699.762 | 597,184.000 | 234,923.785 | 24,879.000 | 30390 | 139,398.235 | 0.833 |
| PPO-CP | 600 | 12000 | 588,150.417 | 559,570.500 | 228,403.492 | 26,723.050 | 35200 | 148,342.157 | 0.833 |
| MultiHint | 600 | 12000 | 539,978.960 | 533,458.000 | 223,275.552 | 21,613.000 | 32198 | 145,928.212 | 0.833 |
| Hybrid | 600 | 12000 | 532,249.977 | 519,520.000 | 218,967.590 | 23,545.050 | 32875 | 142,412.440 | 0.833 |

![weighted](../backend/experiments/phase17/charts/02-weighted.png)

[Figure 2 in SVG](../backend/experiments/phase17/charts/02-weighted.svg)

![total](../backend/experiments/phase17/charts/03-total.png)

[Figure 3 in SVG](../backend/experiments/phase17/charts/03-total.svg)

![throughput](../backend/experiments/phase17/charts/05-throughput.png)

[Figure 5 in SVG](../backend/experiments/phase17/charts/05-throughput.svg)

### Runtime and independent eligibility

Seconds are mean and P95 measured serial stage totals per input, including preparation and validation.
Portfolio and CP include conventional prerequisites. Assisted arms include their own proposal.
MultiHint sums shared stages once. Hybrid uses its actual elapsed engine call including conflicts,
ETA and explanations. Other arms exclude common snapshot setup and presentation.
Solver seconds sum native search wall times, excluding probes. These are shared-call estimates
for comparators, with no separate isolated latency experiment.

| Arm | Mean-s | P95-s | Solver-s |
|---|---|---|---|
| FCFS | 0.319 | 0.516 | - |
| STATIC | 0.301 | 0.462 | - |
| EDD | 0.322 | 0.477 | - |
| DELAY | 0.321 | 0.526 | - |
| AGING | 0.328 | 0.462 | - |
| Portfolio | 1.591 | 2.203 | - |
| CP | 2.410 | 3.162 | 0.384 |
| GNN-CP | 1.371 | 1.673 | 0.417 |
| PPO-CP | 2.752 | 3.979 | 0.414 |
| MultiHint | 4.081 | 5.160 | 1.213 |
| Hybrid | 6.744 | 9.079 | 1.213 |

| Provider | Eligible | Verdict | Solver | Exact | Mean-gap |
|---|---|---|---|---|---|
| AGING | 600 | VALID 600 | - | 0 | - |
| CP | 599 | NOT_ASSESSED 1, VALID 599 | FEASIBLE 599, HINT_REJECTED 1 | 0 | 0.971 |
| DELAY | 600 | VALID 600 | - | 0 | - |
| EDD | 600 | VALID 600 | - | 0 | - |
| FCFS | 600 | VALID 600 | - | 0 | - |
| GNN | 600 | VALID 600 | - | 0 | - |
| GNN-CP | 600 | VALID 600 | FEASIBLE 600 | 0 | 0.974 |
| PPO | 600 | VALID 600 | - | 0 | - |
| PPO-CP | 600 | VALID 600 | FEASIBLE 600 | 0 | 0.973 |
| STATIC | 600 | VALID 600 | - | 0 | - |
| control1 | 600 | VALID 600 | FEASIBLE 600 | 0 | 0.973 |
| control2 | 600 | VALID 600 | FEASIBLE 600 | 0 | 0.973 |

Both three-call budgets were observed in 599 cases, counting the shared CP solve once in each.
Hybrid fallback to a rule when CP was unavailable occurred 1 times.
The control includes no learned inference. Equal call caps allow unequal elapsed cost.

At seed 90582 the shared EDD hint probe returned HINT_REJECTED. Its precise cause is unavailable.
Both portfolios ran two searches in that case and Hybrid retained validated EDD. Standalone CP
has 599 cost observations and 600 timed attempts. All other methods have 600 complete costs.
Across 3,000 attempted solve paths there were 2,999 FEASIBLE outcomes, zero optimality proofs,
one unassessed attempt and zero invalid candidate verdicts. Mean gaps above 97% indicate weak lower
bounds. They do not measure distance to the unknown optimum.

![runtime](../backend/experiments/phase17/charts/06-runtime.png)

[Figure 6 in SVG](../backend/experiments/phase17/charts/06-runtime.svg)

![gaps](../backend/experiments/phase17/charts/07-gaps.png)

[Figure 7 in SVG](../backend/experiments/phase17/charts/07-gaps.svg)

### Family means in priority-seconds

| Arm | compound | congestion | maintenance | normal | opposing | single |
|---|---|---|---|---|---|---|
| FCFS | 746,278.140 | 856,808.100 | 702,564.630 | 540,921.410 | 436,058.000 | 571,448.180 |
| STATIC | 726,965.000 | 512,718.290 | 680,503.630 | 559,900.410 | 364,485.000 | 568,157.730 |
| EDD | 690,868.250 | 530,529.310 | 629,298.640 | 519,657.410 | 391,038.000 | 533,000.150 |
| DELAY | 794,789.140 | 612,800.190 | 789,952.820 | 635,017.410 | 472,544.000 | 636,523.660 |
| AGING | 763,941.340 | 831,406.700 | 716,529.630 | 574,026.410 | 427,157.140 | 588,316.190 |
| Portfolio | 690,868.250 | 506,323.360 | 629,298.640 | 519,657.410 | 364,485.000 | 533,000.150 |
| CP | 690,390.190 | 504,686.620 | 629,298.640 | 519,657.121 | 362,856.610 | 533,000.150 |
| GNN-CP | 753,815.260 | 533,115.940 | 714,445.630 | 585,572.410 | 447,136.580 | 600,112.750 |
| PPO-CP | 683,387.460 | 603,035.760 | 714,614.820 | 553,460.780 | 471,601.020 | 502,802.660 |
| MultiHint | 690,390.190 | 504,670.760 | 629,298.640 | 519,657.410 | 362,856.610 | 533,000.150 |
| Hybrid | 683,242.040 | 500,155.880 | 629,298.640 | 516,778.540 | 362,856.610 | 501,168.150 |

![scenarios](../backend/experiments/phase17/charts/04-scenarios.png)

[Figure 4 in SVG](../backend/experiments/phase17/charts/04-scenarios.svg)

![matched](../backend/experiments/phase17/charts/08-matched.png)

[Figure 8 in SVG](../backend/experiments/phase17/charts/08-matched.svg)

## Paired inference

Positive savings favor Hybrid. $\Delta_j=W_{comparator,j}-W_{hybrid,j}$.
Percent saving divides the mean paired difference by the comparator mean.
We resampled complete paired scenarios with replacement 4,000 times per contrast
(NumPy generator seed 42), taking marginal 2.5 and 97.5 percentiles of the mean.
Intervals pool families without stratification. The two-sided exact binomial sign test omits ties
and tests directional balance, a different estimand from mean savings.
Holm step-down adjustment controls family-wise testing over ten contrasts.
The intervals themselves are unadjusted. Wins and losses refer to Hybrid.

| Comparator | Wins | Ties | Losses | Mean-delta | Saving-% | CI-low | CI-high | Sign-p | Holm-p |
|---|---|---|---|---|---|---|---|---|---|
| AGING | 600 | 0 | 0 | 117,979.592 | 18.144 | 110,105.243 | 126,229.080 | 4.82e-181 | 4.82e-180 |
| CP | 216 | 383 | 0 | 7,744.534 | 1.434 | 6,707.861 | 8,813.554 | 1.899e-65 | 3.798e-65 |
| DELAY | 600 | 0 | 0 | 124,687.893 | 18.980 | 122,089.856 | 127,319.026 | 4.82e-181 | 4.82e-180 |
| EDD | 395 | 205 | 0 | 16,815.317 | 3.063 | 15,449.313 | 18,330.717 | 2.478e-119 | 9.914e-119 |
| FCFS | 600 | 0 | 0 | 110,096.433 | 17.140 | 101,061.682 | 119,662.065 | 4.82e-181 | 4.82e-180 |
| GNN-CP | 577 | 23 | 0 | 73,449.785 | 12.126 | 71,427.227 | 75,411.403 | 4.043e-174 | 2.426e-173 |
| MultiHint | 216 | 384 | 0 | 7,728.983 | 1.431 | 6,701.075 | 8,761.617 | 1.899e-65 | 3.798e-65 |
| PPO-CP | 407 | 193 | 0 | 55,900.440 | 9.504 | 51,142.360 | 60,752.862 | 6.051e-123 | 3.025e-122 |
| Portfolio | 375 | 225 | 0 | 8,355.492 | 1.546 | 7,331.062 | 9,403.406 | 2.599e-113 | 7.797e-113 |
| STATIC | 580 | 20 | 0 | 36,538.367 | 6.424 | 34,540.417 | 38,482.901 | 5.054e-175 | 3.538e-174 |

![confidence](../backend/experiments/phase17/charts/09-confidence.png)

[Figure 9 in SVG](../backend/experiments/phase17/charts/09-confidence.svg)

### Selection and attribution

First choices were CP 159, EDD 205, GNN-CP 23, PPO-CP 193, STATIC 20. Learned or learned-assisted sources won 216/600
(36.00%). Relative to the minimum of the conventional portfolio and its first CP solve,
Hybrid improved strictly in 216 cases and MultiHint in 2.
Hybrid includes EDD and the portfolio, so dominance over them is partly guaranteed by selection.
The matched control changes hint diversity and excludes the two raw learned plans. Its comparison
does not identify a causal learning effect or separate training from representation.
Both assisted arms in isolation had higher mean cost than EDD. Neither raw learned proposal
won outright. Hybrid used about 1.65 times the planning
time of MultiHint. Phase 11's precedence accuracy and Phase 12's action legality remain insufficient evidence of dispatch quality.

![selection](../backend/experiments/phase17/charts/10-selection.png)

[Figure 10 in SVG](../backend/experiments/phase17/charts/10-selection.svg)

![ablation](../backend/experiments/phase17/charts/11-ablation.png)

[Figure 11 in SVG](../backend/experiments/phase17/charts/11-ablation.svg)

### Train-class outcomes

Mean delay in seconds. Classes have different routes and objective weights. The objective has no parity guarantee.

| Class | N | FCFS | STATIC | EDD | DELAY | AGING | Portfolio | CP | GNN-CP | PPO-CP | MultiHint | Hybrid |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Express | 4800 | 16,782.327 | 14,203.007 | 13,261.257 | 12,634.446 | 16,215.203 | 13,084.349 | 12,863.097 | 15,181.248 | 13,830.380 | 12,865.266 | 12,396.580 |
| Freight | 2400 | 9,524.058 | 13,356.640 | 16,178.534 | 12,619.929 | 9,944.356 | 16,176.081 | 16,128.327 | 12,764.530 | 14,286.049 | 16,128.769 | 16,021.321 |
| Passenger | 2400 | 6,992.648 | 6,196.293 | 6,332.425 | 6,130.731 | 9,115.259 | 6,466.270 | 7,078.212 | 7,421.378 | 5,423.491 | 7,081.987 | 6,523.986 |
| Rajdhani | 2400 | 9,095.823 | 7,807.455 | 7,213.850 | 15,886.600 | 9,272.825 | 6,884.164 | 6,885.135 | 8,182.541 | 9,730.574 | 6,877.601 | 7,403.430 |

Compared with EDD, Hybrid reduced mean delay for Express and Freight but increased it for Passenger and Rajdhani. Aggregate gains did not benefit every class.

![fairness](../backend/experiments/phase17/charts/12-fairness.png)

[Figure 12 in SVG](../backend/experiments/phase17/charts/12-fairness.svg)

## Realized simulation

The frozen subset 90000 through 90011 includes two scenarios per family. Each runs online EDD,
a fixed initial CP plan, and the same initial planner with at most one event-triggered replan.
The simulator uses Phase 9 settings (0.5 s per solve, 0.005 deterministic, 30 s episode watchdog).
No additional dwell, running or release noise was sampled. Each case runs once with native information
and once with a hidden 2,400 s track closure starting at a seed-specific second from 240 to 359.
The latter six also receive maintenance 60 s later through first onset + 3,000 s.
Only the simulator clock schedules future boundaries. Episode.boundary adds hidden effects at onset.
36/36 matched event prefixes agreed strictly before first revelation.
These strategies do not execute the Phase 13 hybrid.

Delay and holding means include only completed episodes. Throughput uses completed trains
per elapsed simulated hour, including stalled runs when defined. Runtime includes event replay.
Class statistics in summary.json use completed journeys only.

| Strategy | Done/12 | Trains/240 | Unfinished | W-mean | W-median | T-mean | P95-s | Max-s | Hold-s | Trains/h | Runtime-s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hidden fixed | 2 | 40 | 200 | 629,180.000 | 629,180.000 | 252,405.000 | 21,142.500 | 25585 | 172,117.500 | 0.228 | 2.652 |
| Hidden online | 12 | 240 | 0 | 577,732.083 | 564,862.000 | 234,880.583 | 22,961.600 | 29497 | 156,904.167 | 1.420 | 1.875 |
| Hidden replan | 12 | 240 | 0 | 565,860.417 | 564,862.000 | 231,921.750 | 22,961.600 | 29497 | 154,493.083 | 1.420 | 5.548 |
| Known fixed | 12 | 240 | 0 | 553,767.833 | 555,827.500 | 225,039.417 | 21,717.650 | 28218 | 149,152.667 | 1.449 | 2.874 |
| Known online | 12 | 240 | 0 | 562,332.000 | 561,564.500 | 226,998.250 | 22,055.850 | 28218 | 151,148.417 | 1.449 | 1.221 |
| Known replan | 12 | 240 | 0 | 553,767.833 | 555,827.500 | 225,039.417 | 21,717.650 | 28218 | 149,152.667 | 1.449 | 2.784 |

| Strategy | Status | Native | Replans | Fallback | Violations | Exposures |
|---|---|---|---|---|---|---|
| Hidden fixed | COMPLETED 2, STALLED 10 | FEASIBLE 12 | 0 | 0 | 0 | 0 |
| Hidden online | COMPLETED 12 | - | 0 | 0 | 0 | 0 |
| Hidden replan | COMPLETED 12 | FEASIBLE 22 | 10 | 0 | 0 | 0 |
| Known fixed | COMPLETED 12 | FEASIBLE 12 | 0 | 0 | 0 | 0 |
| Known online | COMPLETED 12 | - | 0 | 0 | 0 | 0 |
| Known replan | COMPLETED 12 | FEASIBLE 12 | 0 | 0 | 0 | 0 |

Known disruptions, replan versus online EDD over 12 pairs. 3 wins, 9 ties, 0 losses. Mean saving 8,564.2 priority-seconds.

Hidden disruptions, replan versus online EDD over 12 pairs. 4 wins, 8 ties, 0 losses. Mean saving 11,871.7 priority-seconds.

Ten hidden fixed schedules stalled with PLAN_WITHHELD and 200 unfinished train obligations.
There were no deadlocked or timed-out episodes. The two completed fixed cases are a selected subset.
No delay was imputed to unfinished journeys. This small matched study is descriptive.

![recovery](../backend/experiments/phase17/charts/13-recovery.png)

[Figure 13 in SVG](../backend/experiments/phase17/charts/13-recovery.svg)

![outcomes](../backend/experiments/phase17/charts/14-outcomes.png)

[Figure 14 in SVG](../backend/experiments/phase17/charts/14-outcomes.svg)

## Mandatory maintenance

Seeds 90000 through 90005 use the first six Phase 14 request templates on fresh scenarios.
Six bounded placements share the same requests and use cached identical windows.
Best is the minimum validated delay over sampled placements. The no-work reference is ineligible.
A sample minimum cannot prove global optimality. Costs can change under bounded search even when
a placement looks harmless.

| Placement | N | Mean-W | Median-W |
|---|---|---|---|
| best | 6 | 549,659.333 | 545,803.000 |
| early | 6 | 573,185.000 | 571,379.000 |
| fixed | 6 | 592,379.000 | 615,791.500 |
| late | 6 | 596,643.167 | 602,852.500 |
| low | 6 | 581,801.500 | 602,136.500 |
| reference | 6 | 553,677.167 | 559,211.500 |
| third | 6 | 587,226.000 | 601,730.500 |
| two_thirds | 6 | 597,116.167 | 593,261.500 |

| Seed | Required | Fulfilled | Best-W | Delta-vs-reference |
|---|---|---|---|---|
| 90000 | 1 | 1 | 535674 | 16200 |
| 90001 | 2 | 2 | 555932 | 21684 |
| 90002 | 1 | 1 | 661494 | -30692 |
| 90003 | 2 | 2 | 523836 | -60339 |
| 90004 | 1 | 1 | 370738 | 7980 |
| 90005 | 2 | 2 | 650282 | 21060 |

The sample best even beats the bounded no-work reference on average. This reflects different search trajectories. It cannot establish a benefit from imposing restrictions.

![maintenance](../backend/experiments/phase17/charts/15-maintenance.png)

[Figure 15 in SVG](../backend/experiments/phase17/charts/15-maintenance.svg)

## Verification and scope

Rebuilt 600 initial snapshots from deterministic journals and checked manifest binding.
Revalidated 1800 returned hybrid options against trusted inputs, matching validation IDs and costs.
On each first option the missing-train probe yielded INVALID 600 and the stale binding probe
yielded STALE_OR_UNBOUND 600. Replayed 72 simulator journals to their final fingerprints.
Revalidated 18 returned work schedules and 27 request occurrences across options,
including duration, bounds, capacity and resource restrictions. Occurrences include repeated requests in alternatives.

Backend regression result was 606 passed, 2 warnings in 220.13s (0:03:40). The two dependency warnings concern Starlette and PyTorch Geometric.
The suite includes Phase 15 concurrent append, tampering, rollback, historical replay and checkpoint checks.
Figure 16 uses the archived Phase 15 benchmark. Figure 17 uses the verification record and this regression log.
The guard checks, console gateway and decision routes keep actions within synthetic planning, simulation and record keeping.
No railway command adapter or physical actuation pathway was identified. Hash chains assume trusted external references.
The database and both sidecars matched backup bytes and 2,271 historical artifact hashes matched.

Frontend lint returned zero errors with 40 existing Oxlint warnings. See the [verification record](VERIFICATION.md)
and [analytics capture](screens17/08-analytics.png) for browser and build evidence.

![audit](../backend/experiments/phase17/charts/16-audit.png)

[Figure 16 in SVG](../backend/experiments/phase17/charts/16-audit.svg)

![tests](../backend/experiments/phase17/charts/17-tests.png)

[Figure 17 in SVG](../backend/experiments/phase17/charts/17-tests.svg)

![validation](../backend/experiments/phase17/charts/18-validation.png)

[Figure 18 in SVG](../backend/experiments/phase17/charts/18-validation.svg)

## Reproduction

Use a fresh working copy with the pinned environments and historical experiments.
Keep freeze.json and immutable manifests. For a new timing replication use a separate output copy
without the case, pilot, simulation, maintenance and check folders. Never replace published evidence.
In an existing run, the study skips recorded seeds, including recorded errors.
The verification command resumes persisted checks. Assertions must be enabled.
Use Windows PowerShell from backend, Python 3.12.6 and the existing frontend environment.

~~~powershell
$py = ".\.venv312\Scripts\python.exe"
& $py -m experiments.phase17.study freeze
& $py -m experiments.phase17.study pilot 1
& $py -m experiments.phase17.protocol previous
& $py -m experiments.phase17.protocol audit
& $py -m experiments.phase17.supplement
& $py -u -m experiments.phase17.study cases 5
& $py -u -m experiments.phase17.study sim 1
& $py -u -m experiments.phase17.study maintenance 1
& $py -u -m experiments.phase17.verify
& $py -m experiments.phase17.aggregate
& $py -m pytest -q --tb=short
Push-Location ../frontend
npm.cmd run lint
npm.cmd run build
Pop-Location
& $py -m experiments.phase17.browser
# qa reads the archived Windows PowerShell Tee-Object logs
& $py -m experiments.phase17.qa
& $py -m experiments.phase17.charts
& $py -m experiments.phase17.report
& $py -m experiments.phase17.seal ../../phase14-backup/backend --seal
~~~

The last command requires the local protected pre-existing backup. It reads bytes only.
Compare the supplied artifact_checksums.json before generating a fresh manifest in a replication copy.
Timings, wall-limit outcomes and browser captures can vary. The published QA record is specific to this run.

[Evidence folder](../backend/experiments/phase17/) contains compressed per-seed inputs to analysis,
planning, attempts, simulation, journeys, work and verification tables in JSON and CSV,
the [summary](../backend/experiments/phase17/summary.json), [exception register](../backend/experiments/phase17/exceptions.json)
and [checksums](../backend/experiments/phase17/artifact_checksums.json).
The console imports the small derived analytics.json at build time.

All results concern synthetic timetables on a shared modeled network. Selection, finite solver bounds,
small simulation and maintenance subsets, absent crew and worksite constraints, and lack of field calibration
limit interpretation. There is no certification, field performance estimate or authority to control infrastructure.
