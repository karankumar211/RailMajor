# Train lifecycle

All events take an absolute integer scenario second. Successful operations produce one new immutable snapshot. An unsuccessful operation leaves the old snapshot unchanged.

| Prior lifecycle | Event | Payload resource | Result |
|---|---|---|---|
| No runtime | initialize | none | All pending trains become NOT_RELEASED without occupancy |
| NOT_RELEASED | release | first platform | WAITING at origin after nominal release plus initial delay |
| WAITING or DWELLING | hold_start | occupied holding location | Hold overlay starts |
| Holding | hold_end | same location | Hold ends with lifecycle unchanged |
| WAITING or intermediate DWELLING | enter | next physical block | RUNNING |
| WAITING or intermediate DWELLING | depart | current platform | RUNNING |
| RUNNING | exit | current block | DWELLING at next stop |
| RUNNING | arrive | next platform | DWELLING at next stop |
| Destination DWELLING | complete | destination platform | COMPLETED, final platform released |
| Any | advance | none | Time and restrictions change, train positions remain |

Enter/depart describe the same atomic platform-to-block handover from opposite viewpoints. Exit/arrive likewise describe one block-to-platform handover. Submit one of each pair. Each handover checks both resources and uses the ordered route. The previous resource remains occupied on rejection. Completion is terminal. Holds block movement until explicitly ended. A train in a block retains the preceding stop index until arrival.

Release does not invent an origin arrival. Enter/depart measures departure, exit/arrive measures arrival, and completion records terminal clearance as departure. Each milestone records its accepted event time. Synthetic times describe the prototype's event history and are not real-world observations. The delay is the nonnegative difference from the matching scheduled milestone. Until the first milestone the initial delay is an estimate. The baseline predicts remaining times by adding this delay to scheduled times. Prior predictions are retained when actuals arrive. Advancing the clock alone creates no measurements.
