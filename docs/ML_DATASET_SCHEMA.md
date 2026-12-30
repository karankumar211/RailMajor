# simulation-1 development observations

The five Parquet files in backend/experiments/phase9 have explicit Arrow types and nullability in dataset_schema.json. All measurements use integer scenario seconds except speeds in km/h, lengths in metres, weather as percent of base time and weights in canonical units. The row key is episode plus ordinal within a table. Join episode to episode.parquet and scenario fingerprint to scenario_manifest.json. Names like demo repeat across constructed scale cases. Never join on display ID alone.

| File | Rows | Grain |
|---|---:|---|
| movement.parquet | 171600 | block entry, including censored traversals |
| station.parquet | 200135 | physical station visit, including loops |
| decision.parquet | 4472630 | evaluated request, including blocked retries |
| occupation.parquet | 412795 | observed physical or nested junction interval |
| episode.parquet | 1390 | episode, including stopped attempts |

Movement observations include train, key, route index, class, priority, direction, length, entry speed cap, current weather, active restriction IDs, departure delay, scheduled duration, downstream platform load, pre-entry occupancy and observed hold seconds. Columns at and available mark the observation second. target_runtime, target_exit, target_arrival and target_delay are nullable. Arrival is the atomic exit into the next stop. All 108 unfinished traversals have null future labels. A zero-length censored interval can record an acquisition at interruption.

Decision rows contain state digest, train, request, ready list, selected flag and JSON rejection evidence. A ready train may still fail its physical checks. Use ordinal to distinguish retries at equal times. The event journal, occupation rows, canonical resource definitions and blocked owners support reconstruction of a time-local graph. For fixed plans only the scheduled action is recorded. These observations are not exhaustive RL action masks or optimal labels. Episode stores the status, roster counts, input seed, final snapshot digest and nullable complete weighted objective.

All data are Phase 9 synthetic development records. The large original logs are compressed in episodes. Use replanned overrides for both corrected CP replanning arms. Dataset checksums and per-episode row hashes bind this combined view.
