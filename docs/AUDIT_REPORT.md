# Phase 15 | Audit integrity and replay results

Completed within synthetic research scope, pending review. [Design and chain formula](AUDIT_ARCHITECTURE.md) | [API](AUDIT_API.md) | [Measurements](../backend/experiments/phase15/results.json) | [Statistics](../backend/experiments/phase15/summary.json) | [Checksums](../backend/experiments/phase15/artifact_checksums.json)

## Method

The [study](../backend/experiments/phase15/study.py) creates temporary SQLite files. A separate disposable byte-copy of the private offline backup was migrated from f91a4b61dde1 through p3_001 and the independent audit head p15_001. Before and after, SQLite integrity checks passed and sorted row digest multisets and counts matched for 1,324 rows across 17 pre-existing tables excluding revision metadata. The original database, SHM and WAL matched the private backup. All 2,259 Phase 8-14 manifest entries verified.

The ledger microbenchmark repeatedly stored a fixed two-train synthetic plan with scenario, journal, policy and independent validation evidence under a synthetic identity. 1,000 unique sequential inserts were followed by 400 calls from four threads for 200 new unique keys, each submitted twice. All 1,200 unique events were verified. Timings use perf_counter. Append includes session, writer wait, checks, serialization and commit. It excludes HTTP, authentication, recommendation generation and the service-level full-chain scan. Replay includes a full scan and reconstruction at the first, middle and last sequence of each measured chain length.

| Workload | Mean ms | Median ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|
| Sequential appends |3.034|2.549|5.671|38.795|
| Four threads including retries |8.870|1.777|4.109|991.083|

The concurrent phase took 0.995 s. Throughput = completed requests / elapsed seconds = 402.17 requests/s, or 201.09 new rows/s. Duplicates are cheaper. The maximum exposes contention hidden by the median. SQLite permits a single writer.

| Events | Full verification ms | Median replay ms | Additional bytes | Bytes per event |
|---|---:|---:|---:|---:|
| 1,000 |106.203|120.593|8,359,936|8,359.94|
| 1,200 |133.807|137.828|10,039,296|8,366.08|

Storage growth = (page count at N minus page count at zero) times page size. Divide by N for mean allocated bytes per event. WAL and SHM excluded. One local run with a small repeated fixture and three replay samples per size cannot establish production performance. Larger hybrid and maintenance evidence can exceed 128 KiB per record. The study and tests may compete for machine resources.

![Request latency](../backend/experiments/phase15/charts/latency.png)
![Full verification](../backend/experiments/phase15/charts/verify.png)
![Historical replay](../backend/experiments/phase15/charts/replay.png)
![Storage growth](../backend/experiments/phase15/charts/growth.png)

## Verification

Run from backend with the existing Python 3.12 environment. Use a separate output copy for repeat measurements. The study requires a verified offline backup with an empty WAL. It assigns test-only environment values before importing application storage.

```powershell
.\.venv312\Scripts\python.exe -m experiments.phase15.study ../../phase14-backup/backend/railopt.db
.\.venv312\Scripts\python.exe -m experiments.phase15.charts
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
```

Final regression result was 593 passed, zero failures or skips, 132.40 s. Two inherited deprecations concern Starlette TestClient/httpx and torch_geometric.distributed. Frontend npm.cmd run lint passed using Oxlint with 40 warnings. npm.cmd run build passed with a 512.16 kB chunk warning. Four PNG files verified and four SVGs parsed.

[17 new cases](../backend/test_phase15.py) exercise concurrent uniqueness, rollback, blocked UPDATE/DELETE/REPLACE, five deliberate corruption cases, authentication, controller decisions, restart recovery, missing and mismatched checkpoints, stale display and missing guards. Tests compare exported evidence to the original presentation, reject forged fields and incomplete modifications, recompute objective values, audit stale decisions and reconstruct a prior snapshot after the twin advances. Maintenance review was recovered from a separate interpreter. Migration-copy row checks and the 1,000-event run are separate experiments, excluded from pytest counts.

Early integration runs exposed the frozen Phase 8 source identity and legacy revision assumptions. Final implementation isolates the extension migration without changing prior tests or application code. The replay endpoint explicitly serializes the computed fingerprint. The CSV round-trip test raises the reader limit to accommodate full evidence.

## Limitations

Tamper evidence requires a trustworthy independent reference. An internally coherent rewrite or truncation beyond the latest external checkpoint can evade detection. The server records issuance, not proof of visual observation. The audited workflow is opt-in through a separate application. Existing preview endpoints remain unchanged. This phase provides advisory records only, no physical authority. No Phase 16 work was started.
