# Offline Phase 8 extension

[rail-cpsat-2](MODEL_STRENGTHENING.md) narrows shared visit domains, replaces eligible block pair orders by padded NoOverlap and adds a provable single-bottleneck relaxation. The following v1 reference remains available unchanged.

# Integer scheduling model rail-cpsat-1

Times are absolute scenario seconds. H is the requested end. Each train has a fixed authorized alternating sequence of station and block uses from the current route position. Completed trains have no new decisions and contribute their observed nonnegative weighted delay as a constant.

## Variables

For remaining visit k of train i use integer start s, end e and duration d in [0,H]. Enforce e = s + d. The next start is the preceding end by variable reuse. Release is the first start. The current first start is fixed to the authoritative entry and its end must exceed snapshot time. New releases are bounded below by current time and nominal release plus initial delay. Every final departure must be at most H. There is no optional omission or incomplete-roster objective.

For station k, x(i,k,r) is Boolean for each permitted station track. Enforce sum x = 1. Optional intervals [s,e) exist exactly on selected tracks. Origin and current station identities are fixed. Dwell base b is the greatest of one second, station minimum and nested junction duration. Holding slack w in [0,H] satisfies d = b + w. A non-holding track forces w = 0. Terminal dwell uses the earliest modelled clearance preserving current occupation. Nested junction intervals begin at arrival and last their trusted duration.

The physical block interval uses the authorized arc's physical ID. Travel regime Booleans select exactly one integer departure domain and its computed run duration. A current block remains occupied at least through the next possible second. Modelled running has no discretionary extra slack. See [restrictions](OPTIMIZATION_CONSTRAINTS.md).

## Capacity and precedence

For each resource and second u, concurrent present interval demand must be at most effective capacity. Unit demand uses NoOverlap at capacity one or Cumulative otherwise. Constant unavailable capacity occupies mandatory fixed segments. At each boundary segment reserve nominal capacity minus the minimum applicable capacity.

Where applicable, a Boolean orders each pair of distinct trains on a resource. Activate only when both uses are present. In forward order require the later start to be at least the earlier end plus clearance, or earlier start plus entry headway. Reverse order uses the reverse directional rule. Zero separation leaves independent capacity in force. A zero rule facing a positive reverse rule conservatively breaks simultaneous-entry ties. Historical releases fix predecessor evidence. Explicitly incompatible junction movements require exit plus clearance in one order. Compatible movements remain subject to aggregate capacity.

## Objective and bounds

For destination arrival A and scheduled arrival S define D = max(0,A-S) via integer max equality. Minimize sum of canonical priority times D including completed constants. No secondary term. Weighted cost is bounded by H times the sum of priorities. Reject bounds reaching 2^53 to keep integer comparisons exact in solver double outputs. CP-SAT arithmetic uses finite integer domains.

Let V denote remaining visits, P permitted track choices and n_r resource uses. Timing and assignment size is proportional to V + P plus restriction regimes. Pair constraints can grow as sum of n_r squared. The model reports proto variable, Boolean-domain, interval and constraint counts. Interval constraints are included in total constraints. Optimality applies only to this formulation.
