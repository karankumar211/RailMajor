# Reproduction and artifact provenance

Use the backend Python 3.12.6 environment. No benchmark imports an operator database. New runs belong in an isolated copy. Keep original published files and manifests together. The checked-in service has fixes after the initial freeze, so the original runner intentionally refuses a source mismatch. Use the archived service only for reproducing the original attempts.

* Baseline pilot used one job from each cohort. A first configuration applied periodic reassessment to fixed mode. It was corrected before the study. The second pilot estimated 1349.6 serial seconds. The estimate underrepresented large traced scale jobs. The study used five bounded workers, one solver worker per call. Default runner concurrency is two, maximum six.
* Original study inputs are bound to experiment_manifest.json. In a disposable working copy place service-precorrection.txt at simulation/service.py before invoking the original runner. Keep other simulation sources unchanged. For a new run in a separate copy run --pilot before the study. With unchanged inputs the same runner command resumes. It validates the job ID, grouping, seed and gzip integrity. One coordinator only. Interruptions leave completed atomic records intact. --retry archives exception records. A watchdog outcome never triggers an automatic retry.
* Original fixed execution with a continuing hold suppressed a later hold start. Both replan arms were rerun with the correction verified by correction.py. Original data remain in episodes. Use the current service and correction module to reproduce corrected records in replanned. The correction manifest identifies service-holdfix.txt. No mixed-mode source selection is based on measured outcome. Aggregation replaces both replan arms on every seed and retains the original failure count.
* The historical-completion guard was added after the 53/54 fixture run. service-study.txt includes that guard. The final service additionally accepts optional offline detector alerts with configurable deviation threshold. Neither addition changes the measured study inputs. No detector alerts were supplied in the study. The original exact-reference failure is retained separately. Hash checks cover the distinct revisions.
* Only run aggregation against the intact evidence in a working copy. It checks source identity, scenario coverage and all IDs. Independent replay consumes recorded events, not a new live dispatch. Journal counts include initial history. Wall-clock data are excluded from operational comparisons.

From backend, set OPENBLAS_NUM_THREADS to 1 and run the relevant commands in order, observing the source boundary above.

~~~powershell
$py=".\.venv312\Scripts\python.exe"
$env:OPENBLAS_NUM_THREADS="1"
& $py -m experiments.phase9.smoke
& $py -u -m experiments.phase9.runner --pilot
& $py -u -m experiments.phase9.runner --workers 5
# Restore the current source in the disposable copy for the next steps.
& $py -u -m experiments.phase9.correction
& $py -m experiments.phase9.exact
& $py -u -m experiments.phase9.aggregate
& $py -u -m experiments.phase9.outcomes
& $py -u -m experiments.phase9.verify --repeat
& $py -m experiments.phase9.charts
& $py -m experiments.phase9.verify
& $py -m pytest -q --tb=short
~~~

PNG export reused the reviewed System.Drawing commands in experiments/phase8/png.ps1 with the charts directory set to experiments/phase9/charts. The Windows execution policy was unchanged. The SVG generator and the PNG renderer share charts/source.json. The final verify step indexes outputs including PNG. Compare the existing checksum manifest before rebuilding in a copy.

Seed 32040 through 32239 maps to paired conventional stress, 32340 through 32399 to matched CP study. Uncertainty seed is scenario seed plus 700000. Scale workloads are fixed structural templates indexed 0 through 29 with uncertainty seeds 900000 plus index and jitter disabled. Seed 30042 was replayed only for its historical rolling regression. Formal and robustness Phase 8 operational signatures were compared with all 260 corridor signatures. The final evaluation and future learning ranges remain untouched.

Sixty EDD repeats checked inputs, settings, decisions, event journals, occupations, final state, status, metrics and operational fingerprints. A separate reconstruction checked all 60 full row hashes. Two extra CP replan repeats on the first matched seed also matched. Wall-time termination and process load can change future solver and timeout results.
