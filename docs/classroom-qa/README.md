# RailOpt AI classroom demonstration QA

[Open the screenshot gallery](index.html)

## Scope and environment

The Windows presentation launcher ran with a disposable project root on 127.0.0.1 port 18017. The copied Start-RailOpt.ps1 used the installed Python 3.12 environment. Only the test harness paths and port changed in that copy. The launcher applied both migration chains to a fresh local SQLite database. The existing port 8016 service and original operator files were excluded from browser submissions. Repeated passes shared the disposable ledger, with a fresh Chrome profile and controller for each pass.

## Issues and resolution

| Area | Finding | Change and verification |
|---|---|---|
| Forecasts | Rapidly switching scenarios produced Prediction busy and discarded both rows. | Request each observed entry separately, stop queued work when leaving, retry 429 responses up to three times and keep partial evidence. The seven-scenario cycle returned both forecasts. |
| Evidence | Expanded conflict, recommendation, research and replay panels printed JSON. | Nested, on-demand labelled fields with count summaries, readable train and resource references, original values in titles and explicit missing values. Opened parent panels and sampled nested evidence. The screenshot guard checks for preformatted dumps and JSON object syntax. |
| Research | Previous inference could remain during a new request. A rolling snapshot offered the policy button even though the service requires an initial state. | Clear previous output, separate diagnostics from actual proposals, identify the method and disable the unsupported rolling policy action. Ran graph and policy inference on Normal operations. |
| Simulation | Changing controls could leave a previous result visible. | Clear replay and comparison on input changes. Tested closure, no disruption, weather, replay selection, slider, second policy and all five policy menu entries. |
| Maintenance | Edited parameters could remain beside an unrelated result. Returning could restore default inputs. An impossible window reached the backend. | Invalidate prior output on edit, preserve submitted inputs with the displayed options and explain insufficient time before submission. Tested an impossible window, valid review, navigation away and back, and duration change. |
| Decisions | Rapid clicks and ambiguity between modified and presented scores could confuse the controller. | Guard concurrent workspace actions, retain per-decision protection and identify original alternatives after modification. Double-clicked Accept and checked the exported event count. Rejected a separate proposal, withheld an excessive hold and validated a one-second modification. |
| Dashboard | Ranking depended on array order. The count called every conflict projected. | Select the minimum supplied weighted delay and label the count Conflict findings. Tested both generation and review shortcuts. |
| Navigation and charts | The expanded QA script initially checked the weighted summary while the completion tab was selected. It also tried reading a lazy-loaded dropdown too early. | Restored the correct tab before checking its summary and waited for the selector before enumerating choices. Checked 13 chart controls, authentication, offline indication and reduced motion. |

## Checks

- Frontend commands from frontend/ were node --test names.test.mjs presentation.test.mjs, npm.cmd run lint and npm.cmd run build.
- 15 tests passed with zero failures and skips. Oxlint exited successfully with 40 warnings. Production build succeeded.
- Browser runner was node e2e16.mjs --phase17 --qa against the isolated listener only. Screenshots are individual checkpoints in a browser workflow, not separate unit tests.
- Chrome viewports were 1500 by 1100, 1280 by 720, 850 by 1100 and 390 by 844. The page-width guard allows scrollable tables and the network pan area.
- Matched all 3,563 SHA-256 artifact entries in phases 8 through 15 and 17. The separate 1,480-entry source freeze has one prior difference in prediction/models.py. No scientific code or historical evidence was edited.
- The browser checked original block IDs and 1,800-second request durations, verified the audit chain in the UI and downloaded JSON and CSV. Decisions were advisory throughout.

## Boundaries

The active classroom interface is the scope. The legacy classic query route, external photo credit destination, every possible combination of form values, every generated evidence leaf, physical projector conditions and other browser engines were outside this pass. A viewport check cannot guarantee visibility from the back of a classroom. Wide tables scroll within their panels. Model availability and solver timings depend on the host. The complete backend suite and scientific benchmarks were not rerun.


## Final browser run

The final isolated workflow exited 0. Chrome captured 65 screenshots. Both block selectors cycled through 20 options. Five conflict filter choices, 20 editable trains, four platform choices at the tested stop, seven scenarios and 13 analytics controls were exercised. Export verification found one acceptance for the final controller after the double click (sequence 43). The run replayed accepted, rejected, modified and maintenance evidence and completed sign-out, sign-in and authenticated homepage launch.
