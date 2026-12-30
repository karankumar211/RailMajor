# Operational constraint catalogue

All assumptions describe a configurable synthetic railway model. They carry no signalling authority.

## Candidate and time

Use integer seconds in [simulation_time, horizon). Plan and requested end must coincide within the scenario. Every train appears once. Partial roster overlays are invalid. A pending train can enter at or after release plus initial delay. It remains off-network until initial release. Remaining demand starts with the actual occupied row for an active train, retaining resource and original entry. Past legs are excluded. No candidate release is written as an observation.

Keep the full canonical selected_route. The ordered arcs are the only authorized path in schema 2.0. Local arc direction governs traversal even where a branch changes service direction. No alternate path, reversal, skipping, time gap or overlapping ordinary movement is allowed. Start from stop_index, with a running train already in its outgoing block. Alternate compatible station uses and physical blocks. planned_stops lists only remaining station occupations with exact proposed times including the current stop if dwelling. Use the initial platform at origin. Check service class, direction, platform permission and length. Missing required length withholds clearance.

Station occupations including origin and destination must satisfy station minimum dwell. A block needs ceil(3.6 times metres divided by the lowest train, block or applicable speed limit in km/h) seconds. Apply the largest overlapping runtime percentage once, rounding up again. The entire supplied traversal is checked. This is a conservative whole-traversal approximation.

## Resources

Evaluate all boundaries of demand and capacity disruptions inside the window. Count distinct trains per physical resource on each half-open segment. Unit demand is the only value supported by DispatchPlan. Contradictory rows of the same train fail route checks independently. Shared opposing arcs compete on a single block. Separate tracks have separate IDs. Nominal capacity applies to blocks, platforms, loops and junctions. Test each overlapping capacity limit, thereby enforcing the most restrictive. Track closure, platform unavailability and maintenance reduce availability to zero. Entry against a binding restriction fails. Continued occupation policy may prohibit, permit or require evidence. The last option withholds a verdict when unresolved.

Resource-specific exit-to-entry clearance defaults to the infrastructure headway. ValidationPolicy permits an entry-to-entry override or ordered direction-pair overrides. Zero explicitly disables separation. A missing threshold produces missing coverage. Compare ordered uses from distinct trains including earlier releases. Equality meets the threshold. Ties use start, end and train ID order. Independent boundary and pair enumeration can take quadratic time on dense or heavily reused resources.

## Junctions

An intermediate station with a junction requires an explicit incoming and outgoing movement pair. Crossing extends the Phase 4 mapping with nullable clearance. A junction occupation is nested in the stop, starts at arrival and lasts the specified duration. Check permissions, nominal capacity, temporary restrictions and explicit incompatible pairs in either order. Simultaneous incompatible movement fails even if clearance is unknown. Missing mappings or clearance withhold VALID. Explicitly mapped compatible movements may coexist within capacity. No inference from station identity or incident arc lists alone. Historical traversal is reconstructed from observed arrival and the trusted duration where available. Scenario 2.0 fingerprints are unchanged.

## Outcomes

* COMPLETED reaches the destination and clears it within the horizon.
* ALREADY_COMPLETED preserves a terminal snapshot with empty route, occupations, stops and holds.
* IN_PROGRESS retains a final occupation extending beyond the horizon.
* HELD and on-network DEFERRED require an explicit hold reaching the boundary on a permitted platform or loop. A hold must fit an occupation, retain any observed start and avoid overlap with other holds. Missing release evidence on an existing hold prevents VALID. Explicit proposed releases remain hypothetical.
* Off-network DEFERRED requires an unreleased train whose earliest release is at or beyond the horizon and a pending boundary at index zero.

Continuing outcomes require boundary.resource_id and boundary.stop_index matching the last physical location, with null resource for pending trains. A hold reaching the endpoint describes the left limit. Reassess unfinished trains and any future conflicts at rollover. A finite-window verdict does not establish full-route feasibility or deadlock freedom.
