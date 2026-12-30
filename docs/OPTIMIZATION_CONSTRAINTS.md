# Supported constraints and restrictions

Canonical schema validation verifies topology and directed route continuity. The optimizer keeps the authorized route. It checks class, direction and train length on permitted tracks and requires each mandatory movement map and clearance. Only unit demand and the trusted prohibit-continuation restriction policy are supported. Unknown lengths under mandatory length checking, missing maps, unknown thresholds and incomplete history prevent optimization. Empty compatible assignment sets create an infeasible model.

For a current block, retain the original entry and derive the minimum admissible exit. For an occupied station, preserve the entry, platform, any active hold start and route index. Hold release is proposed, never observed. Completed history remains fixed. Replay provides historical entry and release evidence and arrival-anchored junction movement data. The Phase 5 validator repeats its own operational assessment after extraction.

## Disruptions

Initial release includes the initial delay exactly once. Track closures, platform unavailability and maintenance set available capacity to zero. Capacity reductions use the smallest active value. Partition restrictions over the assessment window into disjoint constant segments. Endpoints touching a restriction do not overlap. Multiple simultaneous limitations never consume duplicate unavailable capacity.

For length L metres and speed v km/h take ceil(18 L / (5 v)). Apply the largest overlapping weather percentage once to this base and round upward. Use the lowest train, track and overlapping temporary speed. Enumerate candidate duration values from speed and weather combinations. For each restriction [a,b) and possible duration d, integer overlap changes at a-d+1 or b. Partition departure times at these boundaries and recompute duration from the original base until stable. Merge ranges sharing a duration into the same allowed departure domain. This covers restrictions beginning during traversal. At most 16 timed speed/weather effects per block are supported.

This is a conservative whole-block model. It can exclude physically possible partial-speed traversals, extended running, arbitrary terminal dwell, unsupported historical movement semantics and alternative routes. An active traversal extended past its computed exit still requires independent checking over the actual proposed interval. Any disagreement with validation is withheld. A finding of model infeasibility does not prove operational infeasibility.
