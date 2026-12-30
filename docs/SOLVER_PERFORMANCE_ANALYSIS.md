# Solver investigation

The Phase 7 96.18 percent mean relative gap measures distance from a weak proof bound. It does not measure schedule error. Small origin delays, broad 0 to 86400 domains, optional assignments and independent local delay floors leave much of the shared-resource waiting invisible to propagation. With linearization and presolve off the short search often accepts an incumbent without resolving contention. The pilot supports this explanation but does not isolate each cause experimentally.

Eight development cases including six prior seeds and two new snapshots were measured before freezing. v1 averaged 1953.1 variables including 677.9 precedence, 405.8 track choices, 129.3 regimes and 552.5 duration and exit variables. The strengthened model averaged 1525.6 variables, with 427.5 fewer pair order decisions. Constraints fell from 3025.1 to 2292.9. Intervals rose from 565.8 to 687.1 because of padded blocks. Summed domain widths fell from 63.96 to 58.88 million. Mean individual delay floor was 66503 weighted seconds. The contention relaxation lifted it to 228397. Mean v2 BEST native evidence alone was 77377. The native search need not report the explicit aggregate inequality as a bound on its original sum objective.

| Pilot arm | Incumbents / 8 | Mean cost when available | Build ms | Native ms |
|---|---:|---:|---:|---:|
| v1 BEST |8|518441|387|282|
| v2 BEST |8|518233|311|181|
| v2 cold |0| unavailable |280|198|
| v2 STATIC |8|529350|325|196|
| v2 EDD |8|540878|300|193|
| v2 BEST two workers |8|510732|309|568|
| v2 BEST presolve |0| unavailable |334|307|
| v2 BEST 0.5 wall |8|517507|282|499|

First seven use 1 s ceiling and 0.005 deterministic units. Presolve used the deterministic allowance with only 76.5 mean branches versus 1342.5 without it. Two workers improved pilot cost at greater native time and variable search order. Select single worker BEST with a larger wall guard for controlled repeats. Fixed probes averaged 46 ms v1 and 38 ms v2. All five baseline assessments averaged 1474 ms together. Repeating them per arm would dominate the search. Development timing varied with machine load. The 3873 s serial estimate uses 800 equivalent core runs plus timed sweeps and repeats. Development used fallback only for missing candidates. Formal selection additionally guards against a worse result and charges full portfolio time.

Time limit labels use the inherited 98 percent proximity rule. SEARCH_STOPPED means neither recorded counter met that rule. It cannot identify the actual internal solver stopping test. No claim of equal work across arms follows from equal configured limits.
