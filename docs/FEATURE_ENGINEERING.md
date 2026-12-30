# Features available at entry

rail-entry-1 uses the exact version immediately after enter or depart. The observation timestamp is the recorded entry second. Reconstruct the pre-admission block count by removing the entering train. A canonical authorized arc supplies the direction and matching physical block. The same features function operates on the Phase 9 observation ledger and the read-only twin adapter.

| Fields | Meaning and units |
|---|---|
| length, train_speed, track_speed, speed | metres and km/h, with speed limited by public active restrictions |
| scheduled, minimum | timetable duration and the canonical physical floor in seconds |
| active, remaining, weather, restriction | active count, longest remaining restriction seconds, percent, visible types |
| load, occupancy, available_capacity | downstream station occupants, other block occupants, nominal free slots |
| delay, holding | nonnegative current departure delay and accumulated observed hold seconds |
| previous, last_delay | prior completed block deviation and prior arrival delay in seconds. At origin use zero and known initial delay |
| offset, index | entry second minus next scheduled arrival, zero-based route position |
| train_class, priority, direction, policy | public operational categories and weight |

The training cohort had constant occupancy, available capacity and nominal track speed. Approximately 99.87 percent of entries had the modal active restriction features. They were retained for diagnostics and physical consistency. Median imputation, numeric scaling and categorical one-hot encoding use training scenarios only. Unknown categories in the offline robustness probe map to all-zero indicator groups. The service instead chooses fallback on unknown categories.
