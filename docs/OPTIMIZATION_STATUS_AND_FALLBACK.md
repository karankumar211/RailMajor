# Status and selection

Read construction, stats.native, stats.termination, reason, selected, fallback, plan and report separately. A missing native status means no native result was obtained. Input rejection and model failure are distinct. A cancelled request produces no eligible candidate.

| Native status | Treatment |
| --- | --- |
| OPTIMAL | Check objective against bound. Only zero gap is marked exact for this model |
| FEASIBLE | Assess incumbent, preserving its bound and gap |
| INFEASIBLE | No incumbent. Result concerns the restricted model |
| MODEL_INVALID | No incumbent. Investigate the model |
| UNKNOWN | No proof of infeasibility. Withhold raw selection |

For usable incumbents, absolute gap is max(0, objective minus lower bound). Relative gap divides by absolute objective. A zero objective with matching bound yields zero, otherwise zero denominator gives null. No incumbent means objective and gap are omitted or null. Limit labels infer proximity within two percent of wall or deterministic budgets. SEARCH_STOPPED leaves the exact reason unresolved. A native OPTIMAL status obtained with a positive gap tolerance can still report a residual gap.

All five conventional candidates and optional supplied input are freshly validated. Require matching scope, snapshot and trusted policy. Compare completed rosters on independent weighted delay. A worse raw candidate, extraction failure, independent rejection, objective discrepancy or missing native solution permits selection of the best matching VALID baseline. An equal raw value retains CP-SAT. Preserve both reports and the reason. No trusted context means no safe fallback. In rolling mode only, rank valid baseline coverage by completed count then completed-cohort weighted delay and stable name. This is a partial assessment and does not establish complete feasibility.

The pure service always leaves current eligibility false. The HTTP adapter checks a fresh head and only considers a selected VALID full-scope result in full mode. Inspect fallback.report for a selected baseline. No client record grants clearance. No decision is recorded.
