# Synthetic railway parameters

research-1 is a research assumption set, with no certified railway or signalling meaning. Profile in backend/app/services/enrichment.py is immutable. Its class order matches corridor-1. Preserve supplied lengths and use the following values only for absent lengths.

| Parameter | Values | Units | Source and rationale |
| --- | --- | --- | --- |
| lengths_m | Rajdhani 550, Express 500, Passenger 350, Freight 700 | metres | synthetic class differentiation within 900 m station tracks |
| duration | 20 | seconds | synthetic junction occupancy inside a typical 60 s dwell |
| clearance | 30 | seconds | synthetic separation after incompatible movements |
| movements | all non-reversing connected pairs | ordered arcs | topology-derived through movements |
| incompatible | all pairs including repeated movement | movement pairs | conservative synthetic exclusion given unknown physical layout |

For this profile inherit every other value from the supplied scenario. Corridor-1 already configures train max_speed_kmh, block_speed_kmh and station_speed_kmh in km/h for physical traversal limits, priorities (unitless service weights), platform_length_m in metres for platform and loop fit, dwell and headway in seconds for occupancy and separation. Resource compatible classes, directions and can_hold permissions restrict station tracks. These generator settings and template speeds are synthetic. Retain source disruption intervals and initial delays without recalibration. Profile changes require a separate trusted version before use in the API.
