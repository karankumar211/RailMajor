# Phase 12 results and decision

**Retain EDD as the conventional fallback.** The frozen PPO checkpoint produced 8.04% more weighted delay than EDD. The best reported mean came from bounded CP-SAT. PPO is available only for research review.

[Architecture](RL_ARCHITECTURE.md) | [Environment](RL_ENVIRONMENT.md) | [Mask](RL_ACTION_MASK.md) | [Reward](RL_REWARD.md) | [Training](RL_TRAINING.md) | [API](RL_API.md) | [Reproduction](RL_REPRODUCIBILITY.md) | [Limitations](RL_LIMITATIONS.md)

## Locked comparison

Each row covers the same 24 full journeys of the roster, four scenarios per family, 20 trains per scenario. Mean and median refer to per-scenario weighted delays. Total and holding are per-scenario means. Max and p95 pool 480 train delays for each method. Delay units are seconds, with priority multipliers on weighted results. Rate is trains per simulated hour. Times are measured seconds per case.

| Method | Mean | Median | Total | Max | P95 | Holding | Rate | Policy | End to end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CP-SAT |532175|526521|221218|28230|21287|143577|1.451|1.040|1.191|
| Portfolio |532506|526521|220853|28230|21287|146497|1.450|.035|2.524|
| EDD |544580|533371|223817|28230|21580|149349|1.449|.007|.497|
| Static |559614|562090|220985|28230|24879|133881|1.450|.007|.492|
| Masked PPO |588346|560957|226324|29313|26536|148543|1.447|.020|.826|
| FCFS |638504|641199|235332|37173|25253|145212|1.496|.007|.476|
| Most delayed |644438|635245|237002|40233|30996|164764|1.495|.007|.534|
| Aging |646517|652436|242199|34900|25576|148821|1.476|.007|.525|
| Random legal |657547|684129|241215|37760|26729|153764|1.503|.002|.822|

All nine rows had 24/24 complete outcomes and zero reported invariant violations, illegal actions, invalid transitions, deadlocks, timeouts or stalls. The portfolio reuses the best completed conventional schedule within each case. Policy time measures ranking calls for rules, inference for PPO, and preparation through assessment for CP-SAT. End-to-end time includes rollout or replay and excludes initialization of common case inputs. Three isolated workers shared CPU resources.

The CP-SAT comparison used the approved Tight model, one worker, two seconds wall budget, deterministic budget 0.01 and the best validated conventional hint. All 24 were FEASIBLE and independently VALID. Each fixed replay completed with the corresponding validated objective. Dynamic robustness probes exclude CP-SAT. Failed and incomplete outcomes, if present, stay in raw files and in coverage denominators. They do not contribute to paired means.

## Scenario-paired differences

Let delta be comparator weighted delay minus PPO weighted delay. Positive values favor PPO. Percentages divide mean delta by mean comparator cost. Intervals are the 2.5 and 97.5 percentiles of 4000 paired scenario bootstrap draws with seed 1042.

| Comparator | PPO wins / ties / losses | Mean delta | 95% interval |
|---|---|---:|---:|
| EDD |10 / 0 / 14|-43766|[-76266, -16010]|
| Static |12 / 0 / 12|-28732|[-66300, 5049]|
| FCFS |16 / 0 / 8|50158|[15800, 90784]|
| Most delayed |18 / 0 / 6|56092|[23048, 85025]|
| Aging |19 / 0 / 5|58171|[25923, 93437]|
| Random |21 / 0 / 3|69201|[44309, 95234]|
| Portfolio |9 / 0 / 15|-55840|[-88879, -26849]|
| CP-SAT |9 / 0 / 15|-56171|[-89333, -27008]|

![Matched outcomes](../backend/experiments/phase12/charts/12.png)

## Generalization and fairness

| Scenario family or stress | Mean EDD | Mean PPO |
|---|---:|---:|
| Normal |519787|543301|
| Single |533636|499888|
| Compound |690796|686066|
| Congestion |502872|626332|
| Opposing |391104|471241|
| Maintenance |629284|703247|
| Unexpected closures, six cases |563098|609271|
| Parameter shift, six cases |493470|591001|

Each stress arm completed all six cases. Surprise cases reveal two disruptions only at their activation boundaries. Changed spacing, block speed and headway jointly increased PPO's deficit to 19.76%. The surprise deficit was 8.20%. The deployment guard rejects nonstandard configuration.

| Train class | N | EDD mean | PPO mean | EDD p95 | PPO p95 |
|---|---:|---:|---:|---:|---:|
| Express |192|12946|13684|19612|28481|
| Freight |96|16475|13758|26977|27785|
| Passenger |96|6178|5298|17592|15218|
| Rajdhani |96|7409|10157|15016|23419|

Mean delay fell for Freight and Passenger while increasing for Express and Rajdhani. The Express tail increased markedly. No fairness dominance follows.

## Ablations

The unweighted training objective yielded 596326 mean weighted delay versus 588346 for the seed-matched primary objective. The repaired unmasked diagnostic yielded 514472 but needed 226 interventions in 405 decisions. The repair changes ordering and invalidates an interpretation as unconstrained learned performance. See [mask mechanism](RL_ACTION_MASK.md) for details. The stored weighted12 result aliases the winner on these runs and does not count as a new independent trial.

[Full numerical evidence](../backend/experiments/phase12/test_summary.json) | [Comparison CSV](../backend/experiments/phase12/comparison.csv) | [All figures](../backend/experiments/phase12/charts/)
