# Phase 5 verification

Python 3.12.6 on Windows 11 build 26300, Intel Core i5-1235U, 12 logical processors. See [commands](VERIFICATION.md). Machine-readable data lives in backend/experiments.

## Labelled fixtures and mutations

validation_cases.py specifies expected classes and reason categories independently before assessment. Three timing and configuration variants of 44 hand-authored cases give 132 distinct plan fingerprints. Variants share templates. They are synthetic regression examples. The following rows are expected verdicts and columns are actual verdicts from validation_labels.json.

| Expected | VALID | INVALID | INDETERMINATE |
| --- | ---: | ---: | ---: |
| VALID | 30 | 0 | 0 |
| INVALID | 0 | 72 | 0 |
| INDETERMINATE | 0 | 0 | 30 |

No false verdicts, reason category mismatches or unexpected failures. Eleven confirmed violations were detected out of eleven, covering block overlap, headway, platform overload, junction incompatibility, omitted route, short dwell, closure, wrong resource, historical rewrite, omitted train and stale version. Two missing evidence mutations were withheld. One equivalent algorithm metadata change retained validity and changed record identity. No unsupported mutations. Only the eleven confirmed violations enter the detection denominator. No real railway accuracy follows.

## Stress

validation_stress.json includes 1,000 deterministic unlabelled timetable copies (seeds 0 through 999) plus the 132 labelled examples. Normal, single, compound and congestion contributed 167 each. Opposing and maintenance contributed 166 each. Candidates copy leg times and station demand with no scheduling search. All 1,000 generated candidates were INVALID. Overlapping raw demand, missing lengths and missing movement maps limit this workload. Use the labelled suite for known outcomes. Do not infer expected verdicts from unlabelled output.

| Snapshot | VALID | INVALID | INDETERMINATE | Total |
| --- | ---: | ---: | ---: | ---: |
| Initial | 21 | 273 | 18 | 312 |
| Intermediate | 9 | 799 | 12 | 820 |
| All | 30 | 1072 | 30 | 1132 |

1,132 attempted and completed, 1,048 scenario fingerprints, 1,132 plan fingerprints, 20,192 scoped trains and 277,619 supplied occupations. Overlapping subsets include 784 active, 208 held, 36 terminal, 126 with active disruptions, 266 with future disruptions, 12 with horizon-crossing occupations and 12 with modelled junctions. Zero labelled mismatches, false labelled VALID, repeat serialization differences, input mutations, scope leaks or unexpected failures. JSON records hard and missing issue counts by category. The totals count findings, including repeated evidence across segments.

The final run took 144.833 s including repeated validation, fixture building and checks. Single assessment mean 44.193 ms, P50 50.222, P95 68.961 and P99 87.695 ms. Part of this run overlapped pytest. Timing is host-load sensitive.

## Scaling

validation_scale.json contains five end-to-end samples per size and a separate set of five component measurements. All ten workloads had VALID verdicts with zero issues. Sparse uses shared blocks with staggered entries. Dense uses independent blocks, simultaneous station demand and an explicitly compatible junction. Each column except setup and memory is a median in milliseconds. Component medians exclude initialization and history checks and need not sum to total. Setup is a separate single measurement. Peak bytes cover a separate Python tracemalloc validation pass excluding existing fixture allocations and native process memory.

| Pattern | Trains | Uses | Setup | Total | Route | Timing | Resource | Objective | Report | Peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sparse | 10 | 50 | 5.2 | 1.805 | 0.229 | 0.041 | 0.216 | 0.063 | 0.674 | 92533 |
| sparse | 20 | 100 | 1.808 | 2.752 | 0.333 | 0.061 | 0.506 | 0.08 | 0.768 | 180853 |
| sparse | 50 | 250 | 5.302 | 8.134 | 0.778 | 0.118 | 2.575 | 0.156 | 1.557 | 458524 |
| sparse | 100 | 500 | 7.654 | 23.087 | 1.534 | 0.238 | 10.31 | 0.334 | 2.704 | 903072 |
| sparse | 200 | 1000 | 23.64 | 63.48 | 3.271 | 0.617 | 39.495 | 0.808 | 7.636 | 1792256 |
| dense | 10 | 60 | 2.133 | 2.108 | 0.225 | 0.035 | 0.141 | 0.045 | 0.644 | 126805 |
| dense | 20 | 120 | 3.798 | 4.007 | 0.428 | 0.051 | 0.295 | 0.061 | 1.282 | 248557 |
| dense | 50 | 300 | 6.087 | 10.746 | 1.205 | 0.12 | 1.525 | 0.18 | 2.687 | 614933 |
| dense | 100 | 600 | 15.785 | 31.092 | 2.431 | 0.231 | 3.871 | 0.342 | 4.703 | 1221218 |
| dense | 200 | 1200 | 32.192 | 99.656 | 29.398 | 1.615 | 57.33 | 2.399 | 39.73 | 2386197 |

These are local measurements without production latency guarantees.
