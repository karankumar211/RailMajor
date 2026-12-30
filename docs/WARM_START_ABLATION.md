# Matched hint ablation

Mean times in seconds. Gain is incumbent cost reduction from that specific validated starting solution. STATIC and EDD pay only their own construction and assessment in raw timing. System selection pays all five. Missing cold costs are undefined.

| Arm | Valid | N | hint_time | verification | first | cost | gain_over_hint | reported_bound | relative_gap | raw_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cold | 0 | 60 | 0 | 1.4e-06 | - | - | - | 30197 | - | 0.55847 |
| edd | 60 | 60 | 0.2809 | 0.039264 | 0.025919 | 5.2794e+05 | 543.88 | 30197 | 0.9519 | 0.94069 |
| primary | 60 | 60 | 1.4125 | 0.039437 | 0.026382 | 5.1277e+05 | 510.58 | 30197 | 0.95049 | 2.088 |
| static | 60 | 60 | 0.26329 | 0.038373 | 0.024651 | 5.3409e+05 | 1023.4 | 30197 | 0.95206 | 0.89754 |

| Arm | Native | Probe | Fallback | System seconds |
| --- | --- | --- | --- | --- |
| cold | {'UNKNOWN': 60} | {'NONE': 60} | 60 | 1.9709 |
| edd | {'FEASIBLE': 60} | {'VERIFIED': 60} | 29 | 2.0722 |
| primary | {'FEASIBLE': 60} | {'VERIFIED': 60} | 0 | 2.088 |
| static | {'FEASIBLE': 60} | {'VERIFIED': 60} | 32 | 2.0467 |
