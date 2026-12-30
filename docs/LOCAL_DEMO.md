## Phase 16.1 entry

The root URL serves the public project homepage. Select Launch Controller for login and registration. With a valid existing session this opens the workspace directly. Use the wordmark to return to the homepage. On tablet or mobile use the top page selector. [Design and verification](DESIGN_REPORT.md).

﻿# Phase 16 | Local demonstration

Use the existing Python 3.12 environment under backend/.venv312 and installed frontend packages. Run from the repository root in Windows PowerShell.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-RailOpt.ps1
```

Wait for Uvicorn to finish initialization, then open [the controller console](http://127.0.0.1:8016/). The script builds React with Vite and runs a single loopback server. For frontend development keep this process running and run npm.cmd run dev from frontend. Vite proxies /api to port 8016. Stop the server with Ctrl+C.

The launcher sets DATABASE_URL to .console16/development.sqlite, disables the default demo account and creates a new temporary JWT signing secret per server start. Existing controller accounts and audited decisions persist. Sign in again after restarting. Do not run Alembic manually against the default project database.

## Walkthrough

1. Choose Create controller account and use a new local username and private password. Registration gives controller access in this isolated demo. Never enter operational credentials.
2. Leave Rolling traffic 27006 selected. Inspect the occupied blocks, directional arrows and train register. Select or focus a block and press Enter for its capacity and speed. Refresh manually or allow the ten-second head check to pick up a change. The simulated clock advances only when synthetic journal events exist.
3. Open Conflicts. Filter findings, select a row and inspect the highlighted resource, train evidence, time window and severity. These are detector findings, not emergency instructions.
4. In Recommendations generate options. Review objective values and independent verdicts. Accept or reject an option. For an override select Modify, load a different eligible option as a starting point, explain the change and validate. The editable field uses the complete DispatchPlan contract. A successful receipt includes a persistent audit sequence. A stale snapshot requires refresh and regeneration.
5. In Audit history inspect chain status, page to the relevant event and choose Replay. Expand historical twin and presentation evidence. JSON and CSV downloads include all records up to the displayed verified sequence. Store exports privately.
6. In Simulation lab choose an EDD or other policy, block and disruption. Compare against the paired conventional alternative. Select either result and move the event slider to inspect the historical progression. A closure or 50% weather runtime penalty applies only to the private scenario copy.
7. In AI research inspect the rolling snapshot's ETA intervals. Switch to normal 27000 for GNN and PPO proposals. The research models expect initial observations. Inference does not issue decisions.
8. In Maintenance enter a mandatory block closure. Review the timeline and cost relative to no new work. Record review only. No option authorizes a closure.
9. In Analytics switch between ten measured views. Compare methods within the same experiment. The chart values do not change with the selected live scenario.

## Troubleshooting

If a request times out or disconnects, inspect audit history before retrying a decision. If no model is available, review diagnostics or use conventional dispatch. A closed or exhausted placement search may return no eligible options. A missing external checkpoint leaves the chain internally verified only. See [audit custody](AUDIT_ARCHITECTURE.md).

[API gateway](CONSOLE_API.md) | [Screenshots and verification](CONSOLE_REPORT.md)
