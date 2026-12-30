## Phase 18 | Release verification

Windows 11, Python 3.12 backend, Node 24, Vite 8.3.1 and installed Chrome. Local execution remains the supported workflow. The scientific study was preserved without retraining or rerunning reserved cases.

| Check | Outcome |
|---|---|
| Backend python -m pytest -q --tb=short | 606 passed, zero failed or skipped, 2 warnings in 150.73 s on temporary SQLite |
| Frontend npm.cmd run lint | Oxlint, 40 existing warnings, zero errors |
| Frontend npm.cmd run build | Passed in 1.48 s |
| RAILOPT_RELEASE_CHECK=1 with python -m experiments.phase17.browser | Isolated Chrome run passed, [17 captures](screens18/), including [analytics](screens18/08-analytics.png), audit exports, offline detection and reauthentication |
| Manuscripts | 101-page report, 120-page handbook and 107-page teammate reference with 84 answered viva questions |
| PDF and Word checks | 328 pages rasterized, 35 images per PDF, no flagged out-of-page text or images. Editable report includes 82 tables, contents and separate figure and table indexes |
| Research integrity | 2,271 earlier entries, 1,292 final entries and 1,480 freeze entries checked against the staged bytes. The manifests overlap. All 690 locally ignored Phase 8 checkpoints were explicitly included |
| Preservation | Byte comparison against private backup matched railopt.db, railopt.db-shm and railopt.db-wal. No original database migration |
| Release inspection | Verified 192 PNG files and parsed 137 SVG files. All local Markdown links in the root README and immediate docs directory resolved. Largest file was 39,024,282 bytes. Staged credentials and database pattern scan found no match |

The two warnings concern the Starlette HTTPX test client and PyTorch Geometric distributed APIs. Git whitespace diagnostics include legacy Markdown line breaks and trailing whitespace in historical sources. Those files retain their original bytes. Automated layout checks do not replace human proofreading. See [release tooling](../tools/release/) and [report](academic/RailOpt_AI_Complete_Project_Report.pdf).

## Phase 17 | Final evaluation

[Methods, results and reproduction commands](FINAL_EVALUATION.md) and [QA evidence](../backend/experiments/phase17/qa.json). All 600 snapshot replays matched. All 1,800 returned schedules revalidated. All 600 stale and 600 incomplete probes were rejected. The simulation replay matched 72 final states and 36 pre-revelation prefixes. Maintenance checks covered 18 returned schedules and 27 work obligations across alternatives. Seed 90582 lost its shared CP hint at the probe. No unvalidated plan replaced it. Ten withheld fixed episodes remain in the [exception register](../backend/experiments/phase17/exceptions.json).

| Check | Observed result |
|---|---|
| Backend pytest with temporary SQLite | 606 passed in 220.13 s, zero failed or skipped, two dependency warnings |
| Audit regression | Concurrency, tamper detection, trusted checkpoint, rollback and replay passed within pytest |
| Frontend npm run lint | Oxlint, 40 existing warnings, zero errors |
| Frontend npm run build | Vite 8.3.1, 1,952 modules, 1.37 s |
| Headless Chrome with isolated migrated SQLite | 17 screenshots, authentication, dashboard, conflicts, review, simulation, predictions, maintenance, audit and exports, analytics, offline detection and reauthentication passed |
| Preservation | 1,480 frozen hashes verified, 2,271 previous artifact entries matched, original database and both sidecars matched protected backup |

The browser harness copies the unchanged gateway and built assets to a temporary project directory so the gateway's fixed development database guard stays active. The server shuts down after testing. [Planning](screens17/08-analytics.png) and [realized completion](screens17/08-realized.png) use the saved derived data. The public homepage retains earlier evidence. No physical control interface was identified in the reviewed routes or services.

## Phase 16.1 | Browser and performance checks

[Report](DESIGN_REPORT.md) and [Lighthouse measurements](screens161/lighthouse.json). All 606 regressions passed. The Chrome run covered desktop, tablet and mobile layouts and the complete advisory workflow.

## Phase 16 | Console verification

[Commands, browser evidence and limitations](CONSOLE_REPORT.md). 606 passed in 180.85 seconds. The final Chrome run verified both downloaded export formats. Restart retained historical decisions. Nine screenshots include all eight console pages and a tablet viewport.

## Phase 15 | Advisory decisions and replay

[Phase 15 experiments and verification](AUDIT_REPORT.md). 593 passed including 17 audit cases. Four chart pairs verified. Historical artifact and database comparisons passed.

## Phase 14 | Synthetic maintenance planning

[Phase 14 verification and commands](MAINTENANCE_REPRODUCIBILITY.md). 576 passed, zero failed or skipped. All 72 returned schedules revalidated. Both infeasibility controls returned empty option lists.

## Phase 13 verification

Commands from backend with the existing Python 3.12 environment and isolated conftest database.

| Command | Result |
|---|---|
| .\.venv312\Scripts\python.exe -m pytest -q test_phase13.py --tb=short | 19 passed, 2 warnings in 10.33s |
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | 547 passed, 0 failed, 0 skipped, 2 warnings in 58.64s |

Starlette httpx TestClient and PyTorch Geometric distributed support deprecations remain visible. No changes to historical implementations or dependency locks. Phase 13 has a private 3142-file pre-change backup. Both sidecars and original database were compared by bytes. Historical manifests cover 2104 files in phases 8-12.

Tests cover snapshot and policy mismatch, bad history, incomplete and corrupt proposals, solver objective mismatch, unavailable providers, duplicate elimination, full-scope repair, stale review, controller authentication, input limits, no eligible outcomes and real entry forecast evidence. A separate cold native CP-SAT probe on pilot 25002 with a 0.0000001 s limit returned UNKNOWN / TIME_LIMIT and no eligible solver plan. EDD, FCFS and static were independently valid fallbacks. The bounded engine test for universal independent rejection returned NO_FEASIBLE_RECOMMENDATION.

The [study](HYBRID_BENCHMARK.md) contains all 36 cases, including 360 primary candidate assessments and 108 independently revalidated top options. Nine chart pairs were generated from saved summaries. [Reproduction](HYBRID_REPRODUCIBILITY.md) documents commands and timing scope. Run experiments.phase13.timeout separately for the cold timeout probe.

## Phase 12 verification

The private Phase 12 backup contains 2977 byte-verified existing files, including the original database and both sidecars. The Phase 11 starting-state discrepancy remains unresolved. No retrospective preservation claim is made. The Phase 12 comparison verified identical starting and ending bytes for railopt.db, railopt.db-shm and railopt.db-wal. The WAL was empty. The unmodified Phase 8, 9, 10 and 11 artifact manifests verified 65, 423, 840 and 627 files respectively.

Python 3.12.6, PyTorch 2.8.0+cpu, Gymnasium 1.2.2, Stable-Baselines3 2.7.1 and sb3-contrib 2.7.1 passed compatibility checks. uv pip check reported 88 compatible packages. Commands ran from backend. Tests use the disposable database selected by conftest. Offline experiments use the in-memory URL documented in [reproduction](RL_REPRODUCIBILITY.md).

| Command | Actual result |
|---|---|
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | Existing 508 passed, 2 warnings in 47.97s |
| .\.venv312\Scripts\python.exe -m pytest -q test_phase12.py --tb=short | First 16 passed, 1 warning in 11.59s |
| .\.venv312\Scripts\python.exe -m pytest -q test_phase12.py --tb=short | Expanded 19 passed, 1 failed, 1 warning in 12.11s |
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | Final 528 passed, 0 failed, 0 skipped, 2 warnings in 58.13s |

The expanded parity test exposed different final fingerprints when promoting the first feasible cursor ahead of blocked requests. The fallback now uses unmodified Phase 9 EDD sorting and checks full validation. The parity test passed. First-feasible repair is a separate ablation. The existing Starlette TestClient httpx warning and PyG distributed deprecation remain visible.

| Phase 12 acceptance | Evidence |
|---|---|
| A | Replay, reset, invalid actions, capacity, headway, closure, hidden observation, horizon and timeout tests. Existing reservations and independent validation retained |
| B | Pilot, three CPU seeds, unweighted reward ablation, eight resumable formal segments, checked objective accounting |
| C | Six-family locked comparison, validated CP-SAT replay, two stress groups, paired confidence intervals, class results, mask diagnostic and 20 measured figure pairs including two architecture diagrams |
| D | Pinned registry, read-only scope checks, authenticated bounded endpoints, deterministic inference, validation and EDD fallback tests, memory and latency measurements |
| Boundaries | No operational control, approval workflow change or hybrid integration. Phase 17 and prior research preserved |

The verdict concerns research implementation only. [Results](RL_BENCHMARK.md) do not justify replacing EDD.

## Phase 11 evidence

From backend with .venv312 Python 3.12.6, native CPU tensor, batching, GCN, SAGE, GAT, heterogeneous gradient and reload checks passed. uv pip check reported 78 compatible packages.

| Command | Result |
|---|---|
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | 483 passed, one warning in 55.61s before new tests |
| .\.venv312\Scripts\python.exe -m pytest -q test_phase11.py --tb=short | first run 20 passed, 1 failed, two warnings in 12.51s |
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | intermediate 507 passed, 1 failed, two warnings in 70.78s |
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short | final 508 passed, 0 failed, 0 skipped, two warnings in 64.72s |

The linear head's unused projection had no gradient and is now frozen. The resume loader formerly matched predictions.json.gz alongside scenario jobs. It now requires numbered files. Both failures passed on the final run. Starlette warns about TestClient httpx and PyG imports deprecated distributed support. Neither warning was suppressed.

| Criteria | Status and evidence |
|---|---|
| 1-3, 5 | CPU stack and prior tests passed. 65, 423 and 840 historical checksums verified |
| 4 | Unresolved. Main database SHA-256 C469A7DE7536EC9D5276C0507AD6DFCCDA43AE73EDE7B5D1E7C49E3B95115FE6 matches backup. SHM and WAL were absent at backup and present at 07:01:02 before the baseline suite. Origin unverified. No sidecars removed or restored |
| 6-22 | Graph contracts, replay tests, 366 validated feasible outcomes, pilot ambiguity bounds and partition audit. Intermediate observations have no labels |
| 23-32 | Six policies, logistic and MLP, four GNNs, three seeds, validation freeze, locked scores, bootstrap and ablations |
| 33 | Eligibility assessed. No compatible entry features exist at initialization. Incremental contribution cannot be measured |
| 34-39 | Stress, calibration, fallback, cycles, matched scheduling and explanation results. Unseen counts tested for computational scaling only |
| 40-48 | Pinned research registry, read-only service, authenticated API, profiles, checkpoints, tests, figures and documentation |
| 49-52 | Phase 17 untouched. No RL, production hybrid integration or physical control |

Phase 11 remains PARTIAL. See [reproduction](GNN_REPRODUCIBILITY.md).

## Phase 10 verification and acceptance

From backend with Python 3.12.6, all commands returned success with zero failures and zero skips.

| Command | Result |
|---|---|
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short (before) | 456 passed, 1 warning in 52.17s |
| .\.venv312\Scripts\python.exe -m pytest -q test_phase10.py --tb=short | 27 passed, 1 warning in 7.46s |
| .\.venv312\Scripts\python.exe -m pytest -q experiments/phase10/api_benchmark.py --tb=short | 1 passed, 1 warning in 8.87s |
| .\.venv312\Scripts\python.exe -m pytest -q --tb=short (after) | 483 passed, 1 warning in 54.57s |

The API benchmark is separate. FastAPI TestClient imports Starlette's deprecated httpx integration. The warning remains visible.

| Passed criteria | Evidence |
|---|---|
| 1-5 | Locked CPU dependencies, smoke fits, regression suite, backup byte comparison and historical checksums |
| 6-14 | phase9_audit.json, dataset_manifest.json, scenario_manifest.json and leakage_audit.json document fresh families and partition independence |
| 15-19 | [Feature contract](FEATURE_ENGINEERING.md), [leakage tests](ML_LEAKAGE_PREVENTION.md), [labels](TARGET_CONSTRUCTION.md) and censoring_analysis.json |
| 20-24 | [Reference rules](REGRESSION_BASELINES.md), five model families, direct and residual fits, validation selection and frozen digest |
| 25-31 | [Locked results](REGRESSION_BENCHMARK.md), paired bootstrap, curves, ablations, stress tests, [coverage](PREDICTION_UNCERTAINTY.md) and physical checks |
| 32-38 | Unsupported input and fallback tests, [explanations](MODEL_EXPLAINABILITY.md), [registry](MODEL_REGISTRY.md), read-only replay and bounded controller routes |
| 39-42 | inference_benchmark.json, api_latency.json, [profile](SIMULATOR_PERFORMANCE_PROFILE.md), [resume protocol](ML_REPRODUCIBILITY.md) and 20 chart pairs |
| 43-47 | New tests passed, documentation published locally, Phase 17 held out, no GNN, RL or physical control work |

# Phase 9 verification

From backend, .\.venv312\Scripts\python.exe -m pytest -q --tb=short passed all 387 previous tests in 46.97 s before implementation. The focused test_phase9.py run passed 65 tests in 21.17 s. The combined run passed 452 in 94.56 s. After adding four detector alert cases the final run passed 456 tests with one warning in 65.88 s. No failures or skips. StarletteDeprecationWarning for httpx remains in fastapi/testclient.py. No warnings were suppressed.

See [reproduction and raw provenance](SIMULATION_REPRODUCIBILITY.md), [study results](SIMULATION_BENCHMARK.md) and [dataset safeguards](DATASET_LEAKAGE_PREVENTION.md). The original resume command on the archived frozen source reported pending 0. All 350 original and corrected checkpoint hashes were checked.

| Phase 9 criteria | Result | Evidence |
|---|---|---|
| 1-5 | PASS | Native smoke, pinned dependencies, prior suite and byte comparison against 1012-file private backup |
| 6-12 | PASS | Isolated SimPy service, canonical state, physical calendar, atomic handovers and independent checks |
| 13-18 | PASS | Known and revealed disruptions, visibility tests, five policy ranks, v1 validated execution and explicit rolling limitation |
| 19-23 | PASS | Bounded replans, monitor and replay, closed cycle and temporary waiting tests, six watchdog outcomes |
| 24-29 | PASS | 54 reference cases, 1000 conventional episodes in six families and 60 matched scenarios in both conditions, retained failures |
| 30-33 | PASS | Class summaries, 30 scale attempts, 60 conventional repeats and 1390 canonical journal replays |
| 34-39 | PASS | Five Parquet tables, timestamp and null checks, reserved final partition, controller API, integrity and resume checks |
| 40-44 | PASS | Fifteen measured chart pairs, 69 new passing tests, documentation, advisory isolation and no training |

The exact archive records 42 inherited analytical cases plus 12 simulation cases. Additional tests exercise closed wait cycles, temporary waiting, tentative rollback, stale plans, cancellation, hidden incident visibility, API isolation and detector requests. Fixed-plan stalls and watchdog timeouts remain in all attempt counts.

# Phase 8 verification

From backend run the [reproduction commands](BENCHMARK_REPRODUCIBILITY.md). The final command was .\.venv312\Scripts\python.exe -m pytest -q --tb=short with local TestClient access. Output was 387 passed, 1 warning in 58.42s. Zero failures, skips or deselections. The 362 earlier tests and 25 new cases passed. StarletteDeprecationWarning remains for httpx in fastapi/testclient.py line 1. No dependency changes were made.

Preliminary checks exposed a missing json import in charts, then a missing-candidate test that passed no input tuple (21 passed, one failed, one deselected). The test now uses a valid fixture. Portable aggregation also needed a direct json import. After correction all portable data and aggregate hashes matched, 65 files were indexed including 16 SVG and 16 PNG figures. The runner resume command reported pending 0. The ACL-restricted backup is outside the repository at phase8-backup.

## Acceptance evidence

| Criteria | Outcome | Evidence |
|---|---|---|
| 1-4 | PASS | Full suite, original SQLite trio, previous JSON and v1 source verified against backup |
| 5-8 | PASS | [Pilot diagnosis](SOLVER_PERFORMANCE_ANALYSIS.md), [equivalence proof](MODEL_STRENGTHENING.md), 42 original and four additional optima or infeasibilities matched by both models |
| 9-11 | PASS | [Seed ledger](EXPERIMENT_SEED_PARTITIONS.md), protected future range, frozen manifest and source digest |
| 12-16 | PASS | 600 cases in six equal families, 240 initial and 360 intermediate, 3000 conventional assessments and separate portfolio |
| 17-21 | PASS | Separate raw and fallback records, independent validation, zero candidate discrepancies, matching complete rosters, all UNKNOWN retained |
| 22-25 | PASS | 300 timed solves, 240 matched warm-study arms, native and independent evidence, measured end-to-end time |
| 26-29 | PASS | [Class tails](FAIRNESS_ANALYSIS.md), 30 scale jobs, rolling limitation, 30 controlled and 30 wall repeats |
| 30-32 | PASS | Scenario-paired analysis, 4000 bootstrap draws, effect intervals and Holm family of six |
| 33-35 | PASS | Atomic interruption and resume tests, zero pending on rerun, portable raw data and figure consistency |
| 36-38 | PASS | 25 new tests passed, documentation and research summary complete, no simulator or learning changes |

Synthetic scope only. Rolling conventional search stalled on seed 30042 with unserved release and repeated postponement. No result was substituted. Rolling CP-SAT remains unsupported. The short primary native stops were labelled SEARCH_STOPPED because neither response counter established a precise stop cause under the Phase 7 rule. See [results](OPTIMIZATION_BENCHMARK_RESULTS.md).

# Phase 7 verification

Use PowerShell from backend. Private uv needs executable access. Tests require Windows local sockets and temporary files.

~~~powershell
$uv=(Resolve-Path ../../.tooling/bin/uv.exe).Path
$py=".venv312/Scripts/python.exe"
foreach($f in 'requirements','requirements-dev'){& $uv pip compile "$f.txt" --python $py --output-file "$f.lock" --no-header --quiet}
& $uv pip install --python $py -r requirements-dev.lock
& $uv pip check --python $py
& $uv pip install --python $py -r requirements-dev.lock --offline
& $uv pip check --python $py
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
& $py -m experiments.solver_smoke
& $py -m experiments.optimization_exact
& $py -m experiments.optimization_verify
& $py -m experiments.optimization_scale
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
~~~

The initial compile used existing locks after pinning ortools==9.14.6206. Reproduction requires only installation from the saved locks. The offline check used a populated cache. 52 compatible packages. Native smoke OPTIMAL 4.0. After dependency installation all 290 earlier cases passed with one warning in 59.42 s. Final suite 362 passed, 1 warning in 30.81 s. No failures or skips. The existing Starlette TestClient HTTPX warning remains. See [Phase 7 verification](OPTIMIZATION_VERIFICATION.md). The private phase7-backup contained 222 files. Database and sidecars and baseline artifacts remained identical.

# Phase 6 verification

From backend using Windows temporary-directory and TestClient socket access.

~~~powershell
$py=".\.venv312\Scripts\python.exe"
& $py -m experiments.enrichment_audit
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
~~~

The 6A gate passed 216 tests with one existing warning in 22.00s. All 209 prior cases were retained. The [static audit](SCENARIO_ENRICHMENT.md) passed on 1000 derivatives. The private phase6-backup contained 195 byte-verified files. A disposable database copy passed integrity and foreign key checks. Original DB, WAL and SHM remained byte-identical at both gates.

~~~powershell
& $py -m experiments.dispatch_fixtures
& $py -m experiments.baseline_dispatch_benchmark
& $py -m experiments.dispatch_repeat
& $py -m experiments.dispatch_scale
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
~~~

Final result 290 passed, 1 warning in 29.54s. Zero failed or skipped. The existing Starlette TestClient HTTPX warning persists. Before the last five API and deferral checks the suite passed 285 cases. See [measurements](BASELINE_BENCHMARK.md) for initial fixture failures, corrections and final evidence. Each experiment writes its JSON beside the script. No installs or migrations were required.

# Phase 5 verification

Run from backend in PowerShell with Windows TestClient local socket and temporary directory access.

~~~powershell
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
$py=".\.venv312\Scripts\python.exe"
& $py -m experiments.validation_labels
& $py -m experiments.validation_stress
& $py -m experiments.validation_scale
~~~

Final result was 209 passed, 1 warning in 42.29s, including the unchanged 144 previous cases and 65 new cases. No failures or skips. FastAPI TestClient still raises the Starlette HTTPX deprecation warning. An initial sandboxed invocation stalled on TestClient. Its private temporary directory caused a collection permission error on a retry. After moving that temporary directory outside the repository the first complete run passed 205 cases. Four additional regression cases and coverage fixes preceded the final run.

See [benchmark and labelled outcomes](VALIDATION_BENCHMARK.md). Tests use isolated SQLite files. The original database, WAL and SHM match the private 172-file phase5-backup. No Phase 5 migrations or dependency changes.

# Phase 4 verification

From backend in PowerShell with Python 3.12.6 and local TestClient and temporary file access run

~~~powershell
$py=".\.venv312\Scripts\python.exe"
& $py -m pytest -q --tb=short
& $py -m experiments.conflict_detection_stress
& $py -m experiments.conflict_scale
~~~

Final pytest output was 144 passed, 1 warning in 21.97s. All 92 previous tests and 52 new cases ran with no failures or skips. The FastAPI TestClient HTTPX deprecation warning persists. No upgrades were made. The migration copy regression passed. The original database and both sidecars match phase4-backup byte for byte.

An earlier run reported 1 failed, 138 passed, 1 warning in 21.92s on test_differential[9]. Distinct evidence shared a sort key. After including the full occupation ordering, the following diagnostic ran in a separate shell before the final missing-stop test was added.

~~~powershell
foreach($n in 1,42,777){$env:PYTHONHASHSEED="$n"; & $py -m pytest test_canonical_conflicts.py -q --tb=short -k 'differential or tied or relocation or physical_overload or release_then'}
~~~

Each run reported 16 passed, 35 deselected, 1 warning in 2.31s, 2.24s and 2.18s respectively. See [measurements and limitations](CONFLICT_BENCHMARK.md). Both experiments write JSON beside their scripts. Neither uses the application database.

# Phase 3 verification

Run from railopt-ai/backend in PowerShell. TestClient required Windows local socket access. The tests migrate temporary files and the copy test only reads original database bytes for copying and verification. The experiment scripts write JSON beside their source files.

~~~powershell
$py = ".\.venv312\Scripts\python.exe"
& $py -m pytest -q --tb=short
& $py -m experiments.digital_twin_stress
& $py -m experiments.twin_io
~~~

Final output was 92 passed, 1 warning in 21.58s. All 62 Phase 2 cases ran with 30 new cases. No warning filters were applied. The previous 786 warnings included deprecated utcnow calls in ORM defaults, API, services, CRUD and tests. The one remaining StarletteDeprecationWarning originates in fastapi/testclient.py:1 for use of HTTPX. No dependency upgrades were performed.

The fixture now migrates a clean template with Alembic. The first run failed setup because Phase 2 reserves the legacy record. The fixture now recognizes that sentinel. The historical comparison was updated to separate new runtime tables from the original 17 tables while retaining required key and schema checks. The existing-copy tests and Phase 2 startup test passed. Old schemas fail startup before migration. A separately migrated Phase 2 dataset retained canonical content after upgrade. The original database, its WAL and SHM files, the frozen baseline and previous revision matched the verified phase3-backup.

Concurrent test sessions use a barrier and a shared file-backed SQLite database. Different events against the same version yield one accepted and one stale response. Identical events yield one accepted and one duplicate. A deliberately failed event insert rolls back its head update.

## Stress and diversity

[Reducer results](../backend/experiments/digital_twin_stress.json) use seeds 0 through 999 in the Phase 2 family cycle. The first service releases, starts and ends a hold, enters and exits its first block, and completes when its route has a single leg. Clock events cover zero, disruption boundaries and horizon. The initial run rejected 167 compound platform entries at zero capacity. The positive sequence now stays on the block until the platform reopens at 3600. A regression test checks rejection at 3599. Neither generator nor capacity checks were relaxed.

The final run initialized and checked all 1,000 scenarios in 16.4461 seconds. Of 11,166 events, 9,166 were accepted and 2,000 were expected cross-scenario or backward-time rejections. Zero unexpected failures, occupancy or version errors, leaks, replay mismatches or digest differences. Replay independently reconstructed each final snapshot. These are partial synthetic traces and do not demonstrate operational feasibility, deadlock freedom or solver performance.

For diversity, compare within each family after removing seed, IDs and fingerprints. References use stable structural ordinals. Each family's combined operational profiles, departure release vectors and timetable vectors were distinct for every seed. Normal, single, compound and congestion each had 167 distinct profiles. Opposing and maintenance each had 166. Initial delays and disruption parameters had 161 distinct variants in single and 159 in compound. Other families each had one delay and parameter vector. Locations and resource configurations were constant within each family, including empty disruption sets. No generator changes were made.

[Isolated I/O sample](../backend/experiments/twin_io.json) uses one scenario per family per mode, 55 writes and 55 reads each. It verifies historical replay after each write. TestClient measures in-process authenticated API calls, without network transit. Percentiles use nearest rank. Timings in milliseconds are machine-specific.

| Layer | Samples | Mean | p50 | p95 | p99 |
|---|---:|---:|---:|---:|---:|
| Pure accepted event | 9166 | 0.655 | 0.563 | 1.077 | 1.594 |
| Snapshot JSON decode | 1000 | 0.350 | 0.320 | 0.535 | 0.831 |
| SQLite acceptance | 55 | 6.308 | 4.432 | 8.210 | 77.984 |
| SQLite head read | 55 | 0.672 | 0.567 | 1.296 | 1.867 |
| TestClient write | 55 | 27.937 | 18.207 | 60.402 | 71.538 |
| TestClient state read | 55 | 16.973 | 11.781 | 33.728 | 78.792 |

# Phase 2 verification

From railopt-ai/backend with the preserved Python 3.12.6 environment, the final commands were

~~~powershell
$py = ".\.venv312\Scripts\python.exe"
& $py -m pytest -q --tb=short --disable-warnings
& $py -m experiments.scenario_stress
& $py -m pytest test_migration_copy.py -q -s --tb=short --disable-warnings
~~~

The full suite returned 62 passed, 786 warnings in 15.80s. No failed or skipped cases. The warning summary was suppressed. Windows TestClient local sockets and pytest temporary directories required execution outside the sandbox. A new negative test initially detected a version advance on a partially stamped database. The preflight and explicit transactional DDL fix passed the final suite.

The frozen baseline preceded model changes. test_migration_copy.py copies the database and sidecars into a temporary directory and only opens the copy with SQLite. It compares all historical row digests, primary key columns and foreign keys before and after two upgrades and a new scenario write. It also compares required schema with a fresh upgrade. This run retained 1,324 historical rows in 17 tables plus a separate migration version row, including one user and two controller decisions. If no application database exists the test exercises the frozen predecessor instead. The private phase2-backup directory sits outside Git.

The generator test uses seed i for i=0..999 and cycles normal, single, compound, congestion, opposing, maintenance with counts 167, 167, 167, 167, 166, 166. All 1,000 generated and round-tripped. No failures or duplicate fingerprints. Every 17th seed was repeated, with 59 matches. Total elapsed time was 3.0169695 s. Generation alone took 0.9854805 s with mean 0.98548 ms and maximum 5.282 ms. Timings vary by machine. The machine-readable record is [scenario_stress.json](../backend/experiments/scenario_stress.json).

The default normal seed 42 fingerprint was d1b0464da78093ba53aed71363832aac37a26952ffe06eef51849ee87538b962. Separate interpreter tests changed the clock year and hash seed, comparing complete canonical bytes. These new repeat checks are unrelated to historical score claims. No train execution, deadlock or optimization benchmark was performed.

# Phase 1 verification record

PowerShell commands below are grouped by purpose. Start in railopt-ai unless otherwise indicated. Backup and installation commands record one-time work. Use backend/README.md for a new checkout. The backup includes private environment files and must remain outside Git.

## Inspection and preservation

~~~powershell
git rev-parse --show-toplevel
git --no-optional-locks status -sb
git ls-files
py -0p
Get-Command uv,conda,python -ErrorAction SilentlyContinue
@'
from pathlib import Path
import hashlib,shutil,datetime,sqlite3
root=Path.cwd()
backup=root.parent/('phase1-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
backup.mkdir()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[p for p in root.rglob('*') if p.is_file() and not set(p.parts)&{'.git','node_modules','venv','.venv','__pycache__'}]
for p in files:
 q=backup/p.relative_to(root);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
assert all(digest(p)==digest(backup/p.relative_to(root)) for p in files)
print(backup,len(files))
tmp=backup/'check';tmp.mkdir()
for p in (backup/'backend').glob('railopt.db*'):shutil.copy2(p,tmp)
db=sqlite3.connect(tmp/'railopt.db')
print(db.execute('pragma integrity_check').fetchone(),db.execute("select name from sqlite_master where type='table'").fetchall())
print('fk errors',len(db.execute('pragma foreign_key_check').fetchall()))
'@ | python -B -
~~~

Recorded backup directory was phase1-backup-20261228-200644 next to the repository. The raw copies were kept separate from the integrity-check copy.

## Python

The private interpreter failed to launch. No system interpreter was installed. The initial 3.11 lock resolution was superseded by the 3.12 locks below.

~~~powershell
& "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe" -m pip install --target ../.tooling uv --disable-pip-version-check --retries 1
$env:UV_PYTHON_INSTALL_DIR="$PWD\..\.tooling\python"; $uv=(Resolve-Path ../.tooling/bin/uv.exe).Path; Set-Location backend; 
& $uv venv --python 3.11 .venv311
$py="$env:LOCALAPPDATA/Programs/Python/Python312/python.exe"
& $uv venv --python $py .venv312
& $uv pip install --dry-run --python .venv312/Scripts/python.exe --only-binary :all: ortools simpy torch torch-geometric gymnasium sb3-contrib
foreach($f in 'requirements','requirements-dev'){& $uv pip compile "$f.txt" --python .venv312/Scripts/python.exe --output-file "$f.lock" --no-header --quiet}
& $uv pip install --python .venv312/Scripts/python.exe -r requirements-dev.lock
& $uv pip check --python .venv312/Scripts/python.exe
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
~~~

The separate 3.11 target resolution used --python-version 3.11 with the installed 3.12 interpreter. Both target checks resolved OR-Tools 9.15.6755, SimPy 4.1.2, torch 2.16.0, torch-geometric 2.8.1, Gymnasium 1.4.0 and sb3-contrib 2.9.2. This establishes wheel metadata compatibility only. No future package was installed.

An interim check ran the original 17 adapted cases on Python 3.14 using a temporary pytest target. Run this block only in a separate shell so PYTHONPATH stays isolated.

~~~powershell
$env:UV_PYTHON_INSTALL_DIR="$PWD\..\.tooling\python"; $uv=(Resolve-Path ../.tooling/bin/uv.exe).Path; Set-Location backend; 
& $uv pip install --target ../../.tooling/test-tools --python .venv/Scripts/python.exe pytest --quiet
$env:PYTHONPATH=(Resolve-Path ../../.tooling/test-tools).Path
.\.venv\Scripts\python.exe -m pytest -q --tb=short --disable-warnings
~~~

## Existing SQLite compatibility

Run from the Git root. Fresh and unversioned database cases live in backend/test_stabilization.py. This additional check uses the dated backup and reads the original files only for byte comparison.

~~~powershell
Set-Location backend; @'
from pathlib import Path
import sqlite3,os,tempfile,shutil,subprocess,sys,hashlib
backup=Path('../../phase1-backup-20261228-200644/backend')
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'railopt.db'
 for p in backup.glob('railopt.db*'):
  assert p.read_bytes()==Path(p.name).read_bytes()
  shutil.copy2(p,d)
 def snapshot():
  conn=sqlite3.connect(path)
  assert conn.execute('pragma integrity_check').fetchone()[0]=='ok'
  assert not conn.execute('pragma foreign_key_check').fetchall()
  print(conn.execute('select version_num from alembic_version').fetchall())
  tables=conn.execute("select name from sqlite_master where type='table'").fetchall()
  print(len(tables),sum(conn.execute(f'select count(*) from "{t}"').fetchone()[0] for t, in tables))
  h=hashlib.sha256('\n'.join(conn.iterdump()).encode()).digest();conn.close();return h
 before=snapshot()
 os.environ.update(DATABASE_URL='sqlite:///'+path.as_posix(),ENVIRONMENT='development')
 for n in range(2):
  subprocess.run([sys.executable,'-m','alembic','upgrade','head'],check=True)
  assert snapshot()==before
 from app.database.db import Base,engine
 import app.database.models
 from sqlalchemy import inspect
 i=inspect(engine)
 for t in Base.metadata.sorted_tables:
  cols=set(t.c.keys())-{x['name'] for x in i.get_columns(t.name)}
  if cols:print(t.name,cols)
 engine.dispose()
 print('Original bytes unchanged. Copy dump unchanged.')
'@ | .\.venv312\Scripts\python.exe -
~~~

## Frontend

The clean install originally reproduced the native load failure. A separate diagnostic directory also failed with oxlint@1.81.0. The registry returned 404 for the matching WASI binding. The user approved a JavaScript fallback. The launcher only selects ESLint on Windows for binding load errors. A normal Oxlint rule failure remains a failure.

~~~powershell
Set-Location frontend
node -e "try{require('@oxlint/binding-win32-x64-msvc')}catch(e){console.log(e.message)}"
npm.cmd view @oxlint/binding-wasm32-wasi@1.85.0 version --fetch-retries=0
npm.cmd install --save-dev --save-exact eslint@9 @eslint/js@9 eslint-plugin-react-hooks@5 eslint-plugin-react-refresh@0.4 globals@16 eslint-plugin-react@7 --no-audit --no-fund
npm.cmd run lint
npm.cmd run build
~~~

The lockfile was independently tested in a new directory using the following commands from frontend/.

~~~powershell
$d=New-Item -ItemType Directory ../../phase1-frontend-final
Copy-Item package*.json,src,public,index.html,vite.config.js,.oxlintrc.json,lint.mjs,eslint.config.js $d -Recurse
Set-Location $d
npm.cmd ci --include=optional --no-audit --no-fund
npm.cmd run lint
npm.cmd run build
~~~
