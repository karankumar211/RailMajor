# Controller optimization endpoints

Use the /api/v1 prefix. Authentication and controller role are mandatory. The /api alias is also mounted.

* GET /optimization/configurations returns configuration schema, model version, concurrency and limitations.
* POST /scenarios/{scenario_id}/optimization/cp-sat solves and includes all conventional comparisons.
* POST /scenarios/{scenario_id}/optimization/compare uses the same service and report, avoiding a different objective or validation path.

Example request for a separately initialized research-1 derivative

~~~json
{"version":1,"profile":"research-1","horizon":86400,"mode":"full","warm":"BEST","seconds":2,"workers":1,"seed":42}
~~~

Use standard for fully specified compatible standard inputs. Only server-owned profiles are accepted. historical defaults to false. Version mismatch requires explicit historical mode. Historical results and state changes during computation are withheld. The server ends its read transaction before solving and rereads the authoritative head before reporting eligibility. No reservation persists beyond a request.

One optimization per process is admitted. Further concurrent requests return 429. Online limits include version 500, 60 trains, 400 legs, 500 resources, 500 arcs and 100 disruptions. Configuration fields are bounded and extras rejected. Unknown scenarios return 404, stale selection 409 and malformed profiles or bounds 422. Client-supplied plans and validation overrides are excluded. Input failures within the model return structured non-eligible results.

The response includes model and environment versions, configuration and scope fingerprints, baseline metrics and identifiers, construction status, native search statistics, model counts, extracted plan, independent report, evidence, selection and fallback details. Durations are seconds. See [status semantics](OPTIMIZATION_STATUS_AND_FALLBACK.md). Only humans may consider a recommendation. No railway control or acceptance endpoint is provided.
