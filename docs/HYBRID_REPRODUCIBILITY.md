# Reproducing the Phase 13 experiment

Use a disposable workspace with Python 3.12.6, the Phase 12 CPU environment and reviewed Phase 10-12 bundles. No dependencies changed. Preserve published outputs. For a new study copy only the Phase 13 scripts and the unchanged hybrid package into the corresponding paths in an isolated project copy. The execution module uses the Phase 11 initialization helper and approved validation policy.

The smoke case was 25002. Formal seeds 25104 through 25139 lie between the Phase 8 tuning and formal ranges, below ML reservations. The audit checks operational fingerprints against the Phase 10, 11 and 12 manifests and additional pilot and scheduling cohorts. No Phase 17 input is used.

From backend in PowerShell

```powershell
$py=".\.venv312\Scripts\python.exe"
$env:DATABASE_URL="sqlite:///:memory:"
$env:ENVIRONMENT="testing"
$env:ENABLE_DEMO="false"
$env:JWT_SECRET=[guid]::NewGuid().ToString("N")
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
& $py -u -m experiments.phase13.study audit
& $py -u -m experiments.phase13.study 0
& $py -u -m experiments.phase13.study 1
& $py -u -m experiments.phase13.control
& $py -u -m experiments.phase13.aggregate
& $py -u -m experiments.phase13.charts
& $py -m pytest -q --tb=short
```

The two disjoint study shards ran concurrently in the published run. Each case uses one solver worker per solve, seed 42, 2 wall seconds, 0.01 deterministic seconds and a separate fixed-hint verification budget up to 0.25 s. Primary timing excludes evaluation-only controls. Runtime depends on hardware, initialization and concurrent load. No bitwise solver reproduction is assumed.

Completed cases are reused. Verify hashes before resuming and use a new directory for changed source, hints, weights or settings. The control script revalidates saved options on first processing and measures alternate conventional hint choices. Charts read summary.json. Use an independently trusted artifact_checksums.json.

```python
from pathlib import Path
import hashlib,json
root=Path("experiments/phase13")
for path,h in json.loads((root/"artifact_checksums.json").read_bytes()).items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
```
