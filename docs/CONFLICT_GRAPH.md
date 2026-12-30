# Graph, identity and comparison

app/services/conflicts/graph.py creates a NetworkX MultiGraph. Train nodes include isolates. Two participants share one edge keyed by conflict_id. A single participant or larger group connects to one conflict:<id> node by incidence edges. Count distinct conflict IDs. Edges carry kind, resource, interval, source, severity, occurrence and version. Sorted serialization includes scenario and snapshot context. A future feature extractor can join IDs to Report.conflicts for demand, deficit, priority and underlying uses while retaining group membership.

## Wait evidence

Policy.waits explicitly supplies train, requested resource and observed or hypothetical source. For an unavailable occupied resource with positive effective capacity, direct edges from requester to other current holders retain resource and source. Unassessable requests and waiting or dwelling trains without request data appear in unassessed. NetworkX strongly connected components with multiple trains identify potential circular waits. They can mix hypothetical and observed edges. Inspect provenance before interpreting a component. Alternative capacity, release times and future ownership are unresolved. Absence of cycles gives no deadlock guarantee. There is no automatic recovery.

## Comparing reports

detector.describe hashes scenario identity and fingerprint, resource, kind, reason, sorted train and route positions, and chronological ordinal for repeats. A time shift alone preserves identity when order is stable. Split, merged or reordered repeated segments can change ordinal matches. occurrence additionally hashes snapshot fingerprint and finding evidence. Report.stale checks scope, version and snapshot.

reconciliation.reconcile requires matching scenario identity and fingerprint. Compare complete unfiltered views. A new key is NEW. Old keys against an older snapshot or changed policy are SUPERSEDED. Matched keys are PERSISTENT or UPDATED when interval, limits, measured value, source, related reasons or continuation change. Disappearing keys outside the window are OUTSIDE_HORIZON except fully ended known observations. Relevant coverage gaps yield UNKNOWN and overlapping replacements with shared participants yield SUPERSEDED. Otherwise absence within comparable coverage is CLEARED for that assessment. A recommendation acceptance alone has no effect.

compare returns both reports including coverage, categorized IDs, remaining matched IDs, added and removed resources, and proposed minus original summed finding seconds. Overlapping findings can contribute multiple times. Always inspect NEW alongside remaining. A hypothetical clearance describes demand under that overlay only. feasibility_assessed remains false.
