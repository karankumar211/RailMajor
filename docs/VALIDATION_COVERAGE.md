# Validation coverage

Each report contains one row per category. A proven hard failure yields INVALID even alongside absent evidence. Otherwise missing mandatory evidence yields INDETERMINATE. Only complete applicable hard coverage yields VALID. A category with both failures and missing data displays FAILED. Inspect violations for every missing item. PASSED requires an exercised check. NOT_APPLICABLE contributes no pass. UNASSESSED marks missing evidence.

| Category | Required when applicable | Evidence |
| --- | --- | --- |
| scenario | Yes | Scenario key, fingerprint and policy references |
| state | Yes | Version, snapshot, journal and registry |
| completeness | Yes | Roster and route completion |
| capacity | Yes | Distinct demand per segment |
| headway | Yes | Historical and proposed separation |
| route | Yes | Ordered arcs, station and block transitions |
| compatibility | Yes | Direction, class, platform and length |
| timing | Yes | Release, stop rows, dwell and traversal |
| occupation | Yes | Original entries and completed history |
| junction | Yes | Mapping, interval, incompatibility and clearance |
| disruption | Yes | Binding restrictions and runtime adjustments |
| holding | Yes | Location, duration and backing demand |
| horizon | Yes | Assessment limits and continuing state |
| objective | No | Soft checks of supplied metrics |

Issue classification is hard, missing or soft. Codes, train and resource IDs, required and proposed values, magnitude when available and evidence intervals support deterministic explanations. Scope failures without temporal evidence can have a null interval. Assumptions and limitations are informational. Objective consistency can fail alongside an operational VALID verdict. Never treat an incomplete objective as a full-service result.
