# Resource management

Calendar groups requests by physical ID across directed arcs. Train class, direction, length, hold permissions, station alternatives and known restrictions are inherited from the dispatcher. Arc direction governs block admission even when it differs from the train's overall direction. Unit and multi-capacity tracks, loops and incompatible junction pairs use the existing separation rules. Intervals are half-open.

A trial holds the current track until a block and a legal landing with nested junction uses can be reserved in a single transaction. Reservation rollback restores the touched lists on any rejected row. Alternative tracks are tried in policy order. The stochastic adapter recalculates traversal and dwell before committing. Future reservations create no twin occupants. Ended slots remain as headway evidence. Cancellation removes only unused future reservations of their owner. A stopped episode discards its private future calendar. No preemption occurs.

SimPy processes provide train wake-ups. A single deterministic dispatcher serializes the physical handovers. The monitor tracks actual occupancy separately from predicted landing times and rejects inconsistent handovers.
