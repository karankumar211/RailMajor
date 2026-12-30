# Conflict taxonomy

The primary kind counts one finding per violating segment or separation pair. A segment changes when demand or restrictions change. Counts therefore measure findings, not unique incidents. Resource, sorted train IDs, interval, reason, related codes, evidence, required and actual values accompany a human-readable explanation.

| Primary kind | Evidence |
| --- | --- |
| BLOCK_CAPACITY | Aggregate block demand exceeds availability with insufficient direction detail or a single oversized demand |
| SAME_DIRECTION_OCCUPANCY, OPPOSING_DIRECTION | Block overload with known directions, BLOCK_CAPACITY retained as related. Opposite arcs share demand only on the same physical block |
| PLATFORM_CAPACITY, LOOP_CAPACITY | Concurrent demand exceeds physical capacity |
| HEADWAY | Ordered separation below threshold |
| JUNCTION_INCOMPATIBILITY | Explicit movement pair overlaps or violates clearance |
| TRACK_CLOSURE, PLATFORM_UNAVAILABLE, MAINTENANCE_WINDOW, CAPACITY_REDUCTION | Demand exceeds the lowest temporary limit |
| ROUTE_INCONSISTENCY, TIMING_INCONSISTENCY | Supplied movement or time disagrees with expected route or timing bound |

Report nominal capacity, effective limit (required), concurrent demand (value) and excess. Under restrictions the binding disruption takes precedence with kind and ID as tie breakers. Additional disruption kinds appear in related. ENTRY_RESTRICTED means at least one participant entered under a binding restriction. OCCUPIED_RESTRICTED indicates continuing occupation. Inspect individual starts in mixed groups.

## Headway

Each non-junction resource defaults to its own exit-to-entry headway. Policy.headways can override with entry-to-entry or exit-to-entry seconds globally on that resource or by ordered direction pair. Other pairs retain infrastructure defaults. Null seconds give MISSING_HEADWAY. Zero explicitly disables separation. Equal entry times use deterministic interval order. At a later entry the gap must be at least the configured seconds. Overlapping occupancy is assessed by capacity. An entry deficit inside the same overload becomes a related HEADWAY with the maximum deficit. Standalone headway findings carry the required gap, measured gap and deficit, even for disjoint uses.

## Classification and severity

A present contradiction supported solely by observed or historical uses is observed. Otherwise explicit proposal evidence is hypothetical, an unknown end is uncertain, and remaining demand is projected. A future continuation of a current observation depends on an estimate. Consult coverage independently of the conflict count.

Score is capped at 100. Add 5 base, 4 per affected train, up to 15 for whole 30-second duration units, 8 per excess unit and up to 15 for whole 10-second deficit units. Urgency starts at 20 and decreases by floor(20 times seconds until start divided by urgency_window), stopping at zero. Defaults add 25 for observed evidence, 20 for disruption capacity violations and 10 for designated critical resources. Policy configures these bonuses and the 1800-second window. Priority impact sums train weights separately. These scores are research triage heuristics only.
