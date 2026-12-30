# Phase 11 reproduction

Use a fresh disposable workspace containing the reviewed study scripts and no generated Phase 11 outputs. Preserve prior studies. Use Python 3.12.6 and the backend dev lock with uv's CPU torch backend. The two explicit pins are torch 2.8.0+cpu and torch-geometric 2.7.0. Run from backend with one OpenMP and OpenBLAS thread.

```powershell
$py=".\.venv312\Scripts\python.exe"
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
& $py -m graph_learning.smoke
& $py -m experiments.phase11.teacher pilot
& $py -m graph_learning.models
& $py -m experiments.phase11.ambiguity
```

Review pilot budget and freeze protocol.json before the formal run. The bounded teacher pool uses three workers. Validate completed job hashes against a trusted manifest before resuming. Each job is written atomically. Completed files are reused. A failed teacher row remains in the denominator. Investigate failures separately in a new study directory, retaining originals. There is no automatic replacement or infinite retry loop.

```powershell
& $py -m experiments.phase11.teacher formal
& $py -m experiments.phase11.train
& $py -m experiments.phase11.select
```

Before accessing locked outcomes for comparison, verify the validation winner and temperatures. Record the lowercase SHA-256 of selection.json as selection.sha256 with no trailing newline. Publication checks this pin. The published selection was 7be38bcf81eb80faa32ff1155d41b4edf1e972ede8292c15598a6ec7ac6a8e04. Use separate processes for each module.

```powershell
& $py -m experiments.phase11.evaluate
& $py -m experiments.phase11.schedule
& $py -m experiments.phase11.review
& $py -m experiments.phase11.capacity
& $py -m experiments.phase11.publish
```

Review the resulting registry and local state dictionaries before updating the digest in graph_learning/trust.py. Never accept uploaded checkpoints. After activation run the profile and charts modules using the same prefix. On this host PowerShell script execution is restricted. Local SVGs were rendered using installed headless Edge with a temporary user data directory, viewport width 1080 and the measured panel height from charts/source.json. No policy was changed.

Verify with the following Python snippet from backend. A trusted manifest must be obtained independently of untrusted data.
```python
from pathlib import Path
import hashlib,json
d=Path("experiments/phase11")
for k,h in json.loads((d/"artifact_checksums.json").read_bytes()).items():
    assert hashlib.sha256((d/k).read_bytes()).hexdigest()==h,k
```

The completed training resume loaded 33 verified fits and all partitions. Each fit checkpoint stores model weights and training-only normalization. Interrupted epochs restart at the fit boundary. Hardware timing, solver wall limits and environment versions can affect outcomes. Bitwise retraining equivalence has not been established.
