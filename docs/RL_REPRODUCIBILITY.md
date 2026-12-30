# Reproduction and checkpoint recovery

Use a disposable copy with the approved historical packages, a fresh Phase 12 output tree including scripts and protocol.json, and Python 3.12.6. Resolve requirements-dev.lock with uv's CPU torch backend. The project uses Gymnasium 1.2.2, Stable-Baselines3 and sb3-contrib 2.7.1, PyTorch 2.8.0+cpu and SimPy 4.1.1. Set a throwaway database and credentials before imports. Do not use the operator database.

```powershell
$py=".\.venv312\Scripts\python.exe"
$env:DATABASE_URL="sqlite:///:memory:"
$env:ENVIRONMENT="testing"
$env:ENABLE_DEMO="false"
$env:JWT_SECRET=[guid]::NewGuid().ToString("N")
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
& $py -u -m experiments.phase12.common
& $py -u -m experiments.phase12.train pilot
& $py -u -m experiments.phase12.audit
& $py -u -m experiments.phase12.train formal
& $py -u -m experiments.phase12.evaluate select
```

Review pilot timing and the declared training budget before formal runs. The ledger reserves 50000 and above, including 90000-90599. Phase 8 and 9 historical cases are below 33000. The audit checks older Phase 10 and 11 operational fingerprints and reserves each new seed exclusively. Pilot 36000-36005, training 36120-36155, validation 45600-45611, locked 49200-49223, unexpected closure probe 49320-49325 and parameter shift 49440-49445. The saved partitions.json contains actual identities.

Review the frozen selection before testing. Scoring was split by offset 0, 1 and 2 with stride 3. The following serial equivalent uses the same per-case inputs. Runtime will vary.

```powershell
& $py -u -m experiments.phase12.evaluate test surprise shift
& $py -u -m experiments.phase12.aggregate
& $py -u -m experiments.phase12.publish
```

After independent local review, pin the published digest in railway_rl/trust.py before profiling and serving. Use only trusted local state dictionaries. Reproduced checkpoint bytes may differ.

```powershell
& $py -u -m experiments.phase12.profile
& $py -u -m experiments.phase12.charts
& $py -m pytest -q --tb=short
```

The frozen segment schedule restarts at the most recent complete checkpoint. Rerunning the formal training command verified all eight formal checkpoint records. A missing record retrains that segment. An unexpected hash fails closed. Use a new output tree for changed settings. Per-scenario files are saved atomically. Never reuse published results with different scripts. Preserve failures for review.

From backend, verify a trusted manifest using Python.

```python
from pathlib import Path
import hashlib,json
d=Path("experiments/phase12")
for path, expected in json.loads((d/"artifact_checksums.json").read_bytes()).items():
    assert hashlib.sha256((d/path).read_bytes()).hexdigest()==expected,path
```

[Raw comparison table](../backend/experiments/phase12/comparison.csv) | [Figures](../backend/experiments/phase12/charts/) | [Protocol](../backend/experiments/phase12/protocol.json)
