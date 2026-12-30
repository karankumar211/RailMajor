# Scenario digital twin

This research prototype only records advisory state. It cannot send physical commands. No live data source, conflict engine, feasibility validator or movement scheduler is involved.

## Components

The Phase 2 immutable Scenario (schema 2.0) supplies the timetable, ordered arc IDs, physical blocks, platforms, station rules and disruptions. app/domain/state.py extends the single Snapshot contract. app/domain/events.py defines immutable inputs. app/services/twin/reducer.py handles integer time and lifecycle. occupancy.py computes the physical registry. Neither module needs a database or HTTP. repository.py materializes the current snapshot in SQLite, records accepted events and reconstructs history. app/routes/twin_routes.py authenticates API operations and publishes notifications after commit.

A runtime is explicit. Generate or import the scenario, then initialize it once. The runtime accepts the corridor's PENDING trains at their first scheduled platforms as pre-release inputs. Imported snapshots of already-running trains or alternative initial placements fail explicitly. No current occupation is inferred from planned or predicted stops. The old /section/default interface reads the separate historical tables. Its fallback train projection no longer inserts records during a GET. The legacy /ws stream remains separate.

## Physical occupancy and disruption rules

Every resource has a registry row, including loops and junctions. Each occupant records its train, source and entry time. A release is recorded at the atomic handover. Last release is available directly and earlier releases are reconstructed from the journal. Station exit and entry can be coincident at a zero-duration stop. Such a stop leaves no positive-duration historical interval. Block traversal requires positive duration.

For each event at time t, apply scenario disruptions with start <= t < end. Delay is applied once to the nominal train release. Closures, maintenance and platform unavailability set effective capacity to zero. Capacity reductions take the minimum. Speed is the minimum of nominal and applicable limits. Weather is the maximum runtime percentage, once. These values are exposed to consumers. The reducer never reschedules a train because of a speed limit or weather event.

A restriction starting during occupancy retains the train. occupied_restricted marks current exposure. available means spare capacity for entry. An observation can record over-capacity with an OVER_CAPACITY diagnostic, including the train IDs, resource and event. Synthetic entries beyond effective capacity are rejected. Contradictory route or lifecycle assertions return explicit errors regardless of source. Diagnostics describe the current snapshot. Read earlier versions for historical diagnoses.

## Phase 4 interface and limits

Use the pair (verified Scenario, Snapshot) with matching fingerprint and scenario ID. Check state_version before consuming results. Read positions, stop_index, resource_id, next_resource, timings, resources, active_disruptions and diagnostics. Resolve route arcs to physical blocks. Compare observations with planned and baseline predicted intervals separately. Resource availability alone cannot establish safe separation.

The corridor specifies platform/block handovers. Junction resources expose restrictions and group metadata but lack explicit traversal intervals. No junction occupations are invented. Positive headways, minimum dwell, route conflicts and independent operational validation remain outside this phase. Estimates and restrictions are configurable prototype assumptions.
