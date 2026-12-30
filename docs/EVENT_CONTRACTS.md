# Twin API and events

Use /api/v1/scenarios/{scenario_id}/twin or the /api alias. All twin endpoints require a bearer token for a controller. Writes are limited to development or testing. The shared controller catalog has no tenant ownership policy.

| Method | Suffix | Purpose |
|---|---|---|
| POST | /initialize | Accept initialization at time 0 with expected_version 0 |
| POST | /advance | Accept an advance event |
| POST | /events | Submit a movement or advance event |
| GET | /state | Read the current snapshot and snapshot_fingerprint |
| GET | /state/{version} | Read a replayed version starting at 1 |
| GET | /trains | Position and stop timing records |
| GET | /resources | Observed occupancy and effective restrictions |
| GET | /disruptions | Active disruption definitions |
| GET | /events | Ordered accepted events with version and resulting digest |
| WS | /ws | Scenario-specific committed updates |

Example bodies for scenario demo, with times chosen for a normal corridor origin release

~~~json
{"scenario_id":"demo","event_id":"init","expected_version":0,"time":0,"kind":"initialize"}
~~~

~~~json
{"scenario_id":"demo","event_id":"clock-1","expected_version":1,"time":60,"kind":"advance"}
~~~

~~~json
{"scenario_id":"demo","event_id":"r1","expected_version":2,"time":60,"kind":"release","source":"synthetic","payload":{"train_id":"TR_12423","resource_id":"NDLS_PF_1"}}
~~~

Use stable IDs and preserve the entire request on retry. Source defaults to synthetic. observation is intended for prototype facts and permits recorded capacity contradictions. Only movement events carry a payload. No wall-clock field is required. Event kinds are listed in STATE_MACHINE.md.

Success returns duplicate and state. Exact retries return the original resulting state even after later events. For current data GET /state. Unknown scenarios or versions return 404. Uninitialized runtime, duplicate-ID conflict, a second initialization and stale versions return 409. Transition errors use detail.code with current_version when relevant. Invalid time, references, event shapes and transitions return 422 with a transition code or FastAPI field errors. Authentication failures return 401 or 403.

WebSocket clients send Authorization: Bearer in the handshake. A subscriber receives a subscribed acknowledgement for its scenario. Only fresh committed writes publish scenario_id, state_version, simulation_time, event_type and snapshot_fingerprint. Rejections and duplicate retries produce no updates. Delivery is best effort within one server process. Ignore older notifications and GET /state after reconnect or a gap. Authorization is checked on connection. Browser WebSocket clients without custom header support will need a future authenticated transport integration. The historical dashboard socket is unchanged.
