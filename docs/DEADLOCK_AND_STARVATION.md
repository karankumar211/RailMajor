# Scheduling stalls and fairness

Track blockers at each failed reservation. A known future release, movement completion or restriction boundary allows temporary waiting. A wait edge points from requester to another train holding a blocking reservation. The last pass exposes dependencies. Strongly connected components with multiple trains on no-progress passes are retained as potential cycles. Edges may reflect competing alternatives and synthetic locks. Neither cycle presence nor absence proves global deadlock status.

An unavailable landing, exhausted deterministic budget, no eligible progress or no movement before the scenario ends can produce STALLED. A missing policy map or journal yields UNSUPPORTED_INPUT. A bounded rolling plan may instead retain supported holds through the horizon with explicit obligations. A permanent closure fixture is withheld at the full scenario limit. These outcomes describe this construction method only.

The scheduler reserves downstream tracks before entering blocks and protects an opposing option at shared intermediate stops. This conservative restriction may reject feasible passing arrangements. It does not search every crossing, reverse a route or perform deadlock recovery. Repeated distinct blocking evidence (at least three blocker entries on a granted decision) produces a postponement diagnostic. Inspect remaining blocked requests on stalls. Aging raises preference on a waiting request. Resource restrictions and contention can still prevent service.

Waiting statistics use granted requests. They do not measure the unobserved wait of a request that never received a grant. Consult unfinished IDs, construction status and train coverage alongside class and maximum wait.
