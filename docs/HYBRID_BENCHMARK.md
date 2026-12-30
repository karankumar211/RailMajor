# Phase 13 matched recommendation study

**The hybrid selected a lower weighted-delay option than EDD in 24 of 36 cases and tied in 12.** The mean reduction was 2.97%. Selection took 2.546 s on average compared with 0.114 s for EDD. These are full-horizon synthetic schedule estimates. They do not establish realized benefits in train operation.

[Architecture](HYBRID_ARCHITECTURE.md) | [API](HYBRID_API.md) | [Reproduction](HYBRID_REPRODUCIBILITY.md) | [Raw table](../backend/experiments/phase13/comparison.csv)

## Scope and measures

Six scenarios per family, 20 trains per scenario. For each candidate compute J = sum over the entire roster of priority times max(0, assessed destination arrival minus due time). Delay uses seconds. Weighted delay uses priority-seconds. Every ranking uses the independent validator's J.

All ten primary candidates per scenario were independently VALID. This gives 360 valid attempts, zero rejected or indeterminate outcomes, three distinct recommendations per case and 108 successful post-run revalidations. Eight distinct plans occurred once, nine in 29 cases and ten in six cases. There were no primary solver failures and zero conventional fallback events. EDD can win a tie without being a fallback.

| Method | Mean weighted | Mean total | Seconds | Median solver gap | Hybrid wins / ties / losses |
|---|---:|---:|---:|---:|---|
| EDD |549524|225130|.114|n/a|24 / 12 / 0|
| Conventional portfolio |540985|222958|.590|n/a|24 / 12 / 0|
| CP-SAT |540492|223519|.863|99.13%|14 / 22 / 0|
| GNN-assisted CP-SAT |605956|235128|.568|99.26%|34 / 2 / 0|
| PPO-assisted CP-SAT |584004|227727|1.037|99.19%|24 / 12 / 0|
| Hybrid |533205|219457|2.546|mixed|reference|

Each comparison method was available in all 36 cases. All 108 primary solves returned FEASIBLE with verified hints. There were no proofs of optimality. Method runtimes include required hint production. Hybrid timing also includes detection and explanation. These measurements share the same candidate execution, so they are correlated. The five-policy portfolio minimizes assessed cost across all five feasible plans.

![Mean weighted delay](../backend/experiments/phase13/charts/weighted.png)

## Separating added search from learned hints

The primary engine selected EDD 12 times, conventional CP-SAT 10 times, PPO-assisted CP-SAT 12 times and GNN-assisted CP-SAT twice. Neither direct learned proposal won. Learned-hint solver winners accounted for 38.89% of first choices. The raw GNN and PPO means were 608169 and 586010 respectively. Neither method alone outperformed EDD.

| Candidate pool | Mean weighted delay |
|---|---:|
| EDD |549524|
| Five conventional methods |540985|
| Five plus best-hint CP-SAT |540492|
| Core plus two extra EDD and static solver calls |540492|
| Core plus next two distinct conventional hints |540492|
| Core plus GNN and GNN-assisted solve |540308|
| Core plus PPO and PPO-assisted solve |533389|
| Core plus both assisted solves, raw learned options excluded |533205|
| All primary candidates |533205|

Moving from EDD to best-of-five saved 8539 weighted seconds on average. Adding best-hint CP-SAT saved another 494. Learned-hint solves added 7287 beyond that core, or 1.35%. Equal solver-call counts with EDD and static hints did not reproduce this gain. Because these fixed controls can repeat the best hint, a supplementary post-hoc check also used the three best distinct conventional schedules. All 72 secondary conventional arms in that comparison were valid and the selected mean remained unchanged. This comparison equalizes solver calls, not feature-generation costs. Neither random warm starts nor all possible conventional schedules were tested. The result supports these particular hints as a source of diversity in this cohort. It cannot isolate learning as the unique cause.

## Paired estimates

Mean savings use comparator minus hybrid cost. Intervals resample 36 scenarios with replacement 4000 times using seed 42. EDD savings were 16320 [11021, 22130], portfolio 7780 [4024, 11905] and ordinary CP-SAT 7287 [3350, 11458]. GNN-assisted and PPO-assisted comparisons yielded 72751 [63455, 80873] and 50800 [33618, 70274]. No-loss comparisons arise mechanically because the hybrid includes those candidates. The sample represents recurring templates on a single corridor.

## Family and class effects

| Family | EDD | Ordinary CP | Hybrid |
|---|---:|---:|---:|
| Normal |519671|519671|519671|
| Single |533314|533314|498711|
| Compound |692693|692693|684679|
| Congestion |531116|505106|504003|
| Opposing |391078|362891|362891|
| Maintenance |629275|629275|629275|

| Class | Trains | EDD mean | Hybrid mean | EDD p95 | Hybrid p95 |
|---|---:|---:|---:|---:|---:|
| Express |288|13282|12438|19612|20252|
| Freight |144|16368|16160|27736|27688|
| Passenger |144|6041|6400|17597|17597|
| Rajdhani |144|7310|7428|12565|14802|

Passenger and Rajdhani mean delays increased. Express and Rajdhani tail delays increased. Aggregate savings therefore provide no fairness guarantee.

## Boundaries

Initial states did not meet the Phase 10 block-entry feature contract. No regression contribution is claimed. A separate real entry-event fixture verified the forecast path. The earlier GNN and PPO scheduling deficits stand. The study uses the same corridor, known restrictions, fixed roster and synthetic timings. A validated plan is advisory and still requires human review. These tests do not assess unseen infrastructure or changing conditions during execution.

[Detailed summaries](../backend/experiments/phase13/summary.json) | [Figures](../backend/experiments/phase13/charts/)
