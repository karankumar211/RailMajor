# Scenario time

The UTC epoch is 2025-01-01T08:00:00Z. Start is zero. All scenario times and durations use integer seconds relative to this epoch or integer elapsed seconds. The planning horizon is an exclusive boundary. An interval may finish at the horizon. Simulation time is a snapshot offset. Scheduled timestamps express the requested timetable, predicted timestamps are estimates and actual timestamps describe observed events. None uses today's calendar date.

Occupations use [start, end). Entry is inclusive and release is exclusive. End must exceed start. A scheduled stop can have zero dwell and is then a timestamp rather than a positive occupation. Headway is a separate minimum gap from the earlier resource release to the next entry on the same exclusive resource. Touching intervals have zero gap. No compliance test is implied by successful scenario construction.

Release is the nominal earliest origin departure before initial delay. A delay event [0, delay) describes the same initial_delay field and must never be added twice. Travel seconds are rounded up using block length divided by the lower of train and track speeds.

Overlapping disruption assumptions for future consumers use the most restrictive active capacity and speed limits. Closure, maintenance and unavailability imply zero capacity. Weather uses the highest active runtime percentage, applied once after speed adjustment. Active windows are half-open. Mid-traversal changes and occupancy clearance are future execution policy. Phase 2 records inputs only.

## Phase 3 runtime

Every accepted event explicitly sets the clock to its absolute scenario second. Equal timestamps are serialized by accepted state version. Distinct writers using the same version must reconcile and resubmit after a stale-version response. There is no implicit clock progression, including on reads. Negative and backward timestamps fail. An advance may reach the horizon to inspect final restrictions. Movement at or beyond the exclusive horizon fails. No automatic completion occurs.

Time advances re-evaluate restrictions at the event instant. A window entirely skipped by the client does not generate historical movements or implicit events. See STATE_MACHINE.md for delays and measurements.

Legacy wall-clock metadata now uses datetime.now(UTC). SQLite metadata binding preserves explicit UTC offsets for aware values as ISO-formatted text. Historical offset-free values remain naive and no timezone is inferred. Legacy timetable columns remain on their existing conventions. Canonical operational times are integers throughout.
