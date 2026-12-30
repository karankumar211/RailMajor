# Phase 11 research findings

The study asks whether an observable graph can imitate validated feasible CP-SAT orders on synthetic exclusive blocks. [Teacher quality](TEACHER_LABEL_QUALITY.md) and [scheduling outcomes](GNN_SCHEDULING_EXPERIMENT.md) constrain the interpretation. All results are advisory.

| Partition | Graphs | Nodes | Directed edges | Labeled pairs | A first |
|---|---:|---:|---:|---:|---:|
| Training |192|14560|120438|30086|13475|
| Validation |42|3185|26366|6590|2903|
| Calibration |42|3185|26318|6575|3032|
| Locked |78|5915|48934|12241|5647|
| Shift |12|910|8804|2337|1464|

The selected typed model scored .92917 accuracy, .92742 balanced accuracy, .93950 precision, .90473 recall, .92179 F1, .97566 ROC AUC, .97227 average precision, .20842 log loss and .06765 Brier. Confusion counts TN 6265, FP 329, FN 538 and TP 5109. Mean scenario accuracy was .94419. [Calibration and abstention](GNN_CALIBRATION.md) describes the lower agreement after fallback.

Locked balanced accuracy was .5046 random, .8715 FCFS, .7636 static, .7175 EDD, .8715 delay and .8868 aging. FCFS and delay coincide under these initial request assumptions. Hard rule votes have no probabilistic interpretation. [Model comparison](GNN_MODEL_COMPARISON.md) covers the ML alternatives. A post-selection sensitivity check matched model capacity more closely. A width-111 MLP with 40516 parameters averaged .91968 validation balanced accuracy over three seeds, close to the typed model's .92144. This extra model was never ranked or scored on locked data.

Locked pair accuracy was 100% normal, 99.36% single, 99.24% compound, 81.68% congestion, 86.20% opposing and 100% maintenance. The parameter shift reduced accuracy to 65.51%. Masked length yielded 92.58% in a raw stress probe. The deployed research interface abstains for missing length or changed spacing, headway and block speed. No generalization to an independent network has been established.

| Trains | Sparse seconds | Contended seconds | Contended pairs |
|---|---:|---:|---:|
|10|.039|.063|90|
|20|.047|.162|380|
|50|.127|.736|2450|
|100|.371|3.277|9900|
|200|1.127|13.440|39800|

These are single instrumented offline fixture trials with memory tracing. The largest graph had 205 nodes, 160000 edges, 38.4 MB peak Python allocation and 598.6 MB process peak. Graph construction took 12.692 s, conversion .599 s, forward .038 s, scoring .070 s and calibration .041 s. These fixtures measure computation only. Learned generalization at unseen sizes is unsupported. Cold load was 145 ms. Median initial graph construction and inference over 30 local calls was 16.4 ms before the additional configuration guard. Neither figure measures HTTP throughput.

See [measured figures](../backend/experiments/phase11/charts/) and [reproduction](GNN_REPRODUCIBILITY.md).
