# Controller-only dispatch API

Use the existing controller credentials and /api/v1 prefix. The /api alias also works. GET /dispatch/policies lists ranking choices, available operational profiles and default limits.

POST /scenarios/{scenario_id}/dispatch/baseline accepts the following example for an initialized derivative.

~~~json
{"profile":"research-1","policy":"EDD","version":1,"horizon":86400,"historical":false,"limits":{"depth":2}}
~~~

POST /scenarios/{scenario_id}/dispatch/compare uses the same body without policy and evaluates all five choices. Use standard for existing canonical inputs. research-1 requires a matching enriched corridor. To prepare a separate research dataset, export the scenario from derive(source) using Exchange with its new fingerprint, retain the Derived provenance envelope and use the existing canonical import and twin initialization workflows. The dispatch endpoints create no dataset, event, decision, incident or execution. The validation endpoints accept the same profile under their policy field.

Limits bounds event passes to 20000, interval attempts to 200000, train iterations to 100000 and depth to 1 or 2. The optional wall deadline and score coefficients affect scheduling only. No arbitrary validation policy, candidate approval or client verdict is accepted. Unknown scenarios return 404. Stale version selection without historical mode returns 409. Invalid profiles or windows return 422. Authorization uses existing controller roles.

Results include status, plan when constructed, independent report with metrics and coverage, decisions, reservations, dependencies, obligations, fairness, runtime and eligibility. The pure scheduler always withholds current eligibility. HTTP rereads the head after computation. Only current, nonhistorical, complete, independently VALID full-scope results can be eligible for human consideration. A future decision must check freshness again. The legacy dashboard continues to use separate heuristic routes. No canonical validation can be forged through legacy paths. Frontend integration remains in Phase 16.
