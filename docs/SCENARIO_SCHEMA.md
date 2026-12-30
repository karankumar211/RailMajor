# Scenario schema 2.0

The generator version is corridor-1. All scenario endpoints require a controller bearer token. The prefix is /api/v1/scenarios with /api/scenarios retained.

| Method | Relative path | Result |
|---|---|---|
| POST | root | Generate and append a scenario |
| GET | root | List canonical storage IDs and fingerprints |
| GET | /{id} | Read an exchange envelope |
| GET | /{id}/export | Read the same portable envelope |
| POST | /import | Validate the envelope and append under a new storage ID |
| GET | /{id}/records/{category} | Scoped projections for trains, timetables, movements, disruptions, conflicts or recommendations |

Example creation body

~~~json
{"seed":42,"family":"normal","horizon":86400,"headway":180,"dwell":60,"spacing":300}
~~~

Optional creation field scenario_id selects a unique database key. Omission generates a UUID-based key. Duplicate or reserved keys return 409. Unknown canonical IDs return 404. Invalid bodies, unsupported versions and corrupt fingerprints return 422. Authentication and role failures return 401 or 403. The creation result preserves INITIALIZED and stats. Zero conflict and recommendation counts with analysis_performed=false mean no analysis was performed.

The normal corridor has 11 stations and 20 existing train IDs. single adds an initial delay. compound adds six disruption types. congestion compresses release times. opposing puts two opposite services on one shared block. maintenance closes a block. Additional parameters cover speeds, lengths, priorities and passenger assumptions. See Configuration in app/domain/scenario.py. Seeds are integers from zero through 2^63-1. A horizon too short for the requested timetable is rejected.

Export returns two fields, scenario and fingerprint. The scenario contains explicit schema_version, generator_version, epoch, start, config, stations, resources, arcs, groups, trains and disruptions. POST the complete export unchanged to /import. The digest is lowercase SHA-256 of the normalized scenario serialized as compact UTF-8 JSON with sorted object keys, no NaN, no ASCII escaping and preserved array order. Storage keys, insertion times and runtime state are excluded. Equal contents may coexist under different storage IDs. The digest checks integrity and provides no author authentication.

The dashboard remains attached to legacy/default. New scenario creation will not refresh it with a newly analyzed dataset. Phase 16 covers frontend integration.
