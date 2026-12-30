# Reservation mask and control boundary

![Decision sequence](../backend/experiments/phase12/charts/02.png)

There are 21 discrete slots. Slots 0 through 19 reference the ready list in canonical EDD order. The final slot settles an episode that reached an outcome before presenting any decision. A request can represent an admission or a movement. The agent selects the first grant in a round. It cannot hold time indefinitely.

For each candidate, probe makes a private engine and calendar view and copies each row list. The exact Phase 9 reserve function checks the block, landing, headway, available capacity, junctions and restrictions. Immutable slots can be shared. A failed bundle marks that slot unavailable. The authoritative simulator performs a fresh reservation after selection and checks runtime invariants. An illegal external step raises ValueError without advancing. The study compares each recorded action to actual simulator grants on valid completion.

No feasible request causes the native loop to wait for a release or disruption boundary or classify a stall or deadlock. Irrevocable running movements stay under the original ordering. The episode worker suspends the simulation watchdog during policy deliberation. End-to-end measurements include that time.

With masking, zero illegal slots were selected in 397 decisions. Disabling logit masking left the observable legal flags intact. The frozen actor proposed 226 unavailable slots in 405 decisions. Each was intercepted and changed to the first feasible slot before execution. The resulting 514472 mean weighted delay measures this mixed rule. It cannot be attributed to an unrestricted PPO policy. Moving the first feasible request ahead of previously blocked requests can change retry timing. The service therefore uses the untouched Phase 9 EDD ordering for its fallback.
