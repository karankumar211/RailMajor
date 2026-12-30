# Conventional policy definitions

All five choices use the same event queue, physical rules, route, calendar, movement builder, budgets and validation policy. A ready request is considered for a resource check. A higher rank cannot force allocation. Irrevocable current running entries are considered first. The remaining ascending tuple contains policy key, outstanding request second, negative canonical priority, scheduled destination arrival, train ID and route position.

| Name | Ascending key | Interpretation |
| --- | --- | --- |
| FCFS | request | Earliest outstanding request |
| STATIC | negative priority | Larger priority weight first |
| EDD | scheduled destination arrival | Earliest canonical due date |
| DELAY | negative lateness | Most delayed first |
| AGING | negative score | Dynamic priority with waiting credit |

The initial request is the later of the window start and earliest release. At a station the next request is the earliest modelled departure after minimum dwell. Postponement retains this request time. Initial lateness uses authoritative snapshot delay (possibly estimated). After a proposed landing, lateness is max(0, proposed station arrival minus scheduled arrival). No future actual times are used.

Default score in second-equivalent units = 300 times priority weight + 1 times lateness seconds + 2 times waiting seconds. Waiting is current decision time minus request. Limits provides configurable integer coefficients. Default positive waiting credit increases preference over time. Coefficients are fixed across benchmark families. Ties do not use wall time or hash iteration order.

Decision records retain the remaining ranked request tuples at the attempt, proposed interval, assigned track, time, selected policy, blockers, waiting seconds, lookahead outcome, reason code and explanation. The ranking lists time-ready alternatives. Final physical eligibility is established by the bundle checks.
