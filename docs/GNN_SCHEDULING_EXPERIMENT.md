# Offline scheduling test

The isolated schedule.py adapter gives a private copy of Episode.online a subclass of Engine. Only cursor ordering changes. It retains underway precedence and compares initial pair scores for ready route visits. Count wins minus losses, then use the EDD key. Unknown pairs, low confidence and cycle involvement do not contribute votes. Initial votes are static and can become stale. New restrictions still pass through the existing calendar, admission logic and monitor.

All 420 runs on the same 60 initial conditions completed with VALID execution assessment, zero findings, zero stalls, deadlocks or timeouts. The same stochastic seed and surprise configuration were reused within each scenario. Values are matched cohort means in seconds except throughput in trains per hour.

| Policy | Weighted delay | Total delay | Maximum delay | Holding | Throughput |
|---|---:|---:|---:|---:|---:|
| FCFS |674841|247729|28973|149516|1.480|
| Static |594568|232631|25561|138013|1.429|
| EDD |570415|233399|24474|152497|1.429|
| Delay |688339|249657|34441|167531|1.471|
| Aging |673880|252635|27113|151875|1.445|
| MLP |631914|243493|25893|145733|1.429|
| Typed GNN |631276|243787|25929|145187|1.429|

GNN weighted delay exceeded EDD by 10.67%. Retain EDD for this objective. GNN excluded 2397 initial preferences and used 99651 fallback order evaluations. MLP excluded 2816 with 97822 fallback evaluations. Counts include repeated cursor sorts. For 12 surprise cases GNN averaged 655944 against EDD 592976. For 15 wider jitter cases GNN averaged 648498 against EDD 577399. These subsets overlap.
