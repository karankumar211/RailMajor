# Graph schema precedence-1

A graph binds scenario and snapshot fingerprints, version, time, horizon, feature version 1 and trusted policy digest. Sorted train IDs precede sorted physical resource IDs in a graph-local index. IDs resolve evidence only. Each arc resolves its block through the canonical scenario. Opposing visits therefore share a resource index where the physical block is shared.

Directed triples use 0 for projected demand, 1 for reverse demand, 2 for occupation, 3 for competition, 4 for opposing interaction and 5 for headway. Parallel relationships remain separate. Isolated platforms, loops and junctions retain node features but do not receive precedence labels. The study covers exclusive blocks only.

Pair keys consist of two train indices, physical resource index and the two route indices. The candidate window uses projected overlap or a start separation below headway. Current delay is held constant. Compatible capacity, unavailable capacity and occupied blocks have separate exclusion reasons. Non-overlapping projected movements outside headway are omitted. This screening cannot replace reservation or operational eligibility checks.
