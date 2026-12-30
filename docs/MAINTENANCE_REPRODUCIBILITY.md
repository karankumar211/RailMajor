# Phase 14 verification

From backend in a disposable research copy with the existing Python 3.12 environment. Preserve the published results. Study shards skip stored cases. To recompute use a fresh output tree containing the Phase 14 scripts and prior manifests. The audit compares operational fingerprints against Phases 10-13 and extra fixtures, checks the unused seed range between 25139 and 30000, and freezes scenario, job and source identities. Phase 17 remains reserved.

```powershell
$py=".\.venv312\Scripts\python.exe"
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:DATABASE_URL="sqlite:///:memory:"
$env:ENVIRONMENT="testing"
$env:ENABLE_DEMO="false"
$env:JWT_SECRET=[guid]::NewGuid().ToString("N")
& $py -u -m experiments.phase14.study pilot
& $py -u -m experiments.phase14.study audit
& $py -u -m experiments.phase14.study 0
& $py -u -m experiments.phase14.study 1
& $py -u -m experiments.phase14.study challenges
& $py -u -m experiments.phase14.aggregate
& $py -u -m experiments.phase14.charts
& $py -m pytest -q --tb=short
```

The recorded run used concurrent disjoint shards, one worker per CP solve, seed 42, 0.5 s per placement and a 2 s train budget with deterministic limit 0.01. Runtime and time-limited incumbents can vary. Aggregation and figures use stored data only. [SHA-256 inventory](../backend/experiments/phase14/artifact_checksums.json) covers 55 files. All ten SVGs parsed and all ten 3300 by 1920 PNGs verified.

Backend passed 576 tests in 171.02 s, including 29 new cases and independent checks of all 72 returned options. Zero failures or skips. Two deprecation warnings concern Starlette TestClient/httpx and torch_geometric.distributed. Tests use conftest temporary storage. No schema changes or dependencies added. Frontend npm.cmd run lint used Oxlint (40 warnings, zero errors). npm.cmd run build passed with a 512.16 kB minified JS chunk warning. Original SQLite database, WAL and SHM matched the private backup. All 2204 prior Phase 8-13 artifact entries matched their manifests. See [results and limitations](MAINTENANCE_BENCHMARK.md).
