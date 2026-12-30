# Reproducing Phase 8

Use the existing Python 3.12.6 environment from backend. OR-Tools 9.14.6206 and SciPy are in the existing environment. See experiment_manifest.json for platform, processor, dependency lock hashes, source hash and ID. Use a separate copy with the same line endings and source tree for a fresh measurement. Keep the published artifacts intact. In that copy use a fresh phase8 output directory containing the package source, then run the following PowerShell commands.

~~~powershell
$py=".\.venv312\Scripts\python.exe"
$env:OPENBLAS_NUM_THREADS="1"
& $py -u -m experiments.phase8.pilot
& $py -u -m experiments.phase8.runner --freeze
& $py -u -m experiments.phase8.history
& $py -u -m experiments.phase8.runner --workers 6
& $py -u -m experiments.phase8.analysis
& $py -u -m experiments.phase8.report
& $py -u -m experiments.phase8.charts
& .\experiments\phase8\png.ps1
& $py -c "from experiments.phase8.analysis import ROOT,save,checksums; save(ROOT/'artifact_checksums.json',checksums())"
& $py -m pytest -q --tb=short
~~~

Pilot timings enter the experiment ID. Repeat the same runner command to resume a frozen run. A host or source mismatch fails closed. Default concurrency is two, maximum six. Use one coordinator per checkpoint folder. Each process flushes a temporary file and replaces the destination atomically. Interrupted work without a complete checkpoint is recomputed. Checked successful records are skipped. An exception records a traceback and stops scheduling. Inspect it before using --retry, which archives a failed attempt. Checksum corruption requires restoring the affected record from trusted storage or a fresh folder. No automatic retry of UNKNOWN. ETA is measured elapsed time per completed job times jobs left and fluctuates with job mix.

Raw JSONL is the portable record. formal_results includes the additional arms for subset cases. The individual study files repeat those arms for convenience. Avoid double counting. Ignored checkpoints permit local resume. To regenerate summary data from portable results use python -m experiments.phase8.reaggregate. This uses no solver. Run charts and PNG export afterwards. Compare checksums before replacing any published artifact. Recomputing search under a wall budget may change outcomes. Model and environment hashes deliberately restrict exact resume.

Where local script execution is restricted, run the reviewed drawing commands interactively from the phase8 directory with $charts set to the absolute charts directory. No execution policy change is needed.

The 16 figures are numbered in the order of the study brief in charts/. source.json contains the numeric bars. SVG and 300 dpi PNG use the same measurements. Histogram bins include the left edge and the final right endpoint. The availability panel includes cold and primary fallback counts separately.
