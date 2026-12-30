# Reproducing Phase 10

Use a disposable workspace with Python 3.12.6 and backend/requirements-dev.lock. Preserve previous studies and use an empty Phase 10 output tree containing the study scripts. Retain the reviewed prediction package. Run from backend in PowerShell.

```powershell
$py=".\.venv312\Scripts\python.exe"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
& $py -u -m experiments.phase10.smoke
& $py -u -m experiments.phase10.audit
& $py -u -m experiments.phase10.generate --pilot
& $py -u -m experiments.phase10.generate --workers 4
& $py -u -m experiments.phase10.data
& $py -u -m experiments.phase10.train
```

Inspect the pilot before full generation. Repeating generation verifies completed jobs. Preserve failed jobs for investigation before retrying with --retry. Training checkpoints are per fit. The published resume found zero pending jobs and verified 48 fits. Source digests can depend on checkout location. Never mix checkpoints from different runs.

Review selection.json and freeze its SHA-256 as SELECTION in prediction/trust.py before any locked scoring. Run the next two commands once per study.

```powershell
& $py -u -m experiments.phase10.studies
& $py -u -m experiments.phase10.evaluate
```

Review the locally generated [registry](MODEL_REGISTRY.md), pin model_registry.json as REGISTRY and explicitly activate reviewed tasks before diagnostics. Never auto-trust replacement pickle files.

```powershell
& $py -u -m experiments.phase10.profile
& $py -u -m experiments.phase10.diagnostics
& $py -m pytest -q experiments/phase10/api_benchmark.py --tb=short
& $py -u -m experiments.phase10.charts
.\experiments\phase10\png.ps1
```

PNG rendering uses Windows drawing facilities. Where script execution is restricted use the reviewed drawing commands interactively with the study folder as the script root. Leave system policies intact. Timings and serialized bytes may vary across environments.

Verify published evidence before rerunning any output-producing command. From backend use Python with a trusted copy of artifact_checksums.json.

```python
from pathlib import Path
import hashlib, json
root = Path("experiments/phase10")
for name, expected in json.loads((root/"artifact_checksums.json").read_text()).items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == expected, name
```
