# Phase 9 measured results

The simulator is a synthetic planning research tool. It has no connection to physical control. See [methods](SIMULATION_ARCHITECTURE.md) and [reproduction](SIMULATION_REPRODUCIBILITY.md).

## Paired stress study

200 enriched cases from seeds 32040 through 32239. Normal and single have 34 cases each, the other four families 33 each. Four-round snapshot order is initialization, release, active hold, initialization. Each case uses all five policies with the same identity-keyed release, run and dwell variation. All 1000 completed. The 377818 journal entries include initial history. Zero monitor findings and zero exogenous exposures were recorded in this cohort.

| Policy | Episodes | Mean simulated weighted delay | Mean wall seconds |
|---|---:|---:|---:|
| FCFS |200|654740|1.41|
| STATIC |200|561701|1.37|
| EDD |200|547177|1.44|
| DELAY |200|667320|1.43|
| AGING |200|652819|1.44|

EDD had the smallest mean in this comparison. Its Passenger mean delay was 6434 s and Freight mean delay 16968 s. Freight exceeded four hours of delay on 641 of 800 journeys and four hours holding on 582. Passenger exceeded four hours of delay on 93 of 800. The Phase 8 passenger disadvantage remains relevant to future multi-objective research. Cohorts differ, so these levels cannot establish reversal of the earlier paired result. No finite run establishes starvation freedom.

## Matched CP execution

Seeds 32340 through 32399 cover ten per family, all initialized. Compare known conditions with common surprise conditions separately. Three arms per condition use the same corridor. The stochastic arm isolates seeded closure timing without added run, release or dwell jitter.

| Mode | Conditions | Complete | Mean realized weighted delay among complete | Mean wall s |
|---|---|---:|---:|---:|
| Online EDD | known |60/60|553394|1.03|
| Fixed | known |60/60|545356|2.46|
| Replan | known |60/60|542947|5.71|
| Online EDD | surprise |60/60|573957|1.49|
| Fixed | surprise |10/60|629260|2.26|
| Replan | surprise |60/60|560393|5.24|

All 60 deterministic fixed schedules exactly matched planned weighted delay. The deterministic periodic replan reduced mean cost by 2409 weighted seconds from the initial plan. Surprise replanning exceeded the initial plan by 15036 weighted seconds on average. Fixed surprise results are conditional on ten unaffected completions. All 50 invalidated fixed plans stopped safely at PLAN_WITHHELD. The matched ten had zero planned-versus-realized difference. No imputation or direct full-cohort ranking from this subset is valid.

Across 360 assessments the corrected records contain 350 raw independently valid optimizer calls, 110 replan invocations, no optimization fallback and 116929 journal entries. Fifty surprise schedules needed one new plan. The 60 periodic schedules each invoked one replan. The separate known rolling failure remained unavailable. During the first run, 20 replanning attempts rejected an unmatched hold end. Both replan arms were rerun after correcting the hold schedule. Raw earlier attempts remain archived.

## Recovery and propagation

Recovery is the first successful recorded request after an incident ends where outstanding denied requests are at or below the pre-incident count. Detection occurs at reveal. Count each disruption separately, so a compound case contributes two records if both are observed. For online EDD the 30 single incidents had mean time to next grant 309 s, mean queue growth 12.5, 6.83 directly blocked trains and recovery 26966 s. The 60 compound incident records had corresponding means 272 s, 12.33, 3.42 and 26683 s. All 90 online recoveries were observed. The 50 stopped fixed episodes have censored recovery. Fixed and replanning plans log scheduled grants, without the same rejected-request queue, so their recovery statistic is not comparable with online recovery.

Against the same policy under known conditions, extra mean weighted delay was 20563 s for EDD and 17445 s for replanning across 60 complete pairs each. Replanning uses a different trigger schedule across conditions. These differences include intervention effects. Timing overlap cannot isolate a causal downstream contribution. Per-stop trajectories, holds, resource owners and denial codes remain in the raw evidence. Overlapping reasons are counted as evidence in outcomes.json and should never be summed as exclusive delay seconds.

## Scale and assurance

Each size has three sparse and three contended two-block workloads. Python tracing and competing processes affect these measurements.

| Trains | Completed | Events | Mean events/s | Mean virtual seconds/s | Mean wall s |
|---|---:|---:|---:|---:|---:|
|10|6/6|420|275.9|1462.6|0.36|
|20|6/6|840|165.8|935.9|1.51|
|50|6/6|2100|137.1|883.4|20.82|
|100|3/6|2733|77.6|506.4|49.40|
|200|3/6|4873|59.4|380.6|52.83|

Six contended 100 and 200 train jobs hit the cooperative 90 s watchdog. Peak traced Python allocation was 37554037 bytes. Peak process working set was 210558976 bytes including earlier allocations and native libraries. This does not establish general 200-train capability. All 1390 published histories replayed. No unauthorized movement or runtime invariant finding was recorded. The constructed closed cycle and exogenous exposure are tested separately. The 54 reference cases passed after an initial terminal-state edge case was corrected. Figures 01 through 15 use these measured records.
