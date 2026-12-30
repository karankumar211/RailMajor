# Phase 16 | Integrated console verification

[Demo guide](LOCAL_DEMO.md) | [API matrix](CONSOLE_API.md) | [Browser test](../frontend/e2e16.mjs) | [Integration tests](../backend/test_phase16.py)

The standalone gateway and eight React views are ready for synthetic review. The launcher uses a new local database and preserves the existing research code. Core and audit migrations succeeded on initial startup and on restart.

## Reproduction

From the project root with the existing installed packages, launch the server in its own PowerShell window. Wait for application startup before running browser tests.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-RailOpt.ps1
```

From a second PowerShell window in the same directory run the regression and browser checks.

```powershell
Set-Location backend
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
Set-Location ../frontend
npm.cmd run lint
npm.cmd run build
node e2e16.mjs
```

The Node browser test uses Chrome through a local debugging pipe and a temporary profile. Set CHROME_PATH if needed. Repeating it registers a synthetic account and writes real development audit events. It replaces only the Phase 16 screenshot outputs. Never point this test at an operational store.

| Check | Recorded outcome |
|---|---|
| Backend | 606 passed, zero failed or skipped, 180.85 s. Two inherited warnings about Starlette/httpx and PyTorch Geometric |
| Gateway | 13 additional cases, including controller protection on ten endpoints, stale and empty options, two-policy weather simulation, GNN and PPO proposals |
| Frontend | Oxlint 0 errors and 40 warnings outside the new UI. Vite built 1,930 modules in 1.30 s, JS 544.45 kB, gzip 168.74 kB. Chunk warning above 500 kB |
| Browser | Successful Chrome run with real HTTP, failed login, registration, seven seeded cases available, rolling twin, conflict evidence, three validated recommendations, acceptance, invalid and valid edits, closure simulation, ETA, maintenance review, replay, downloads, chart switching, offline detection, recovery and new login |
| Restart | All seven pre-restart events verified and decision 4 replayed as accepted. After final browser pass all 12 development events verified internally. No external checkpoint configured |
| Preservation | All 2,271 Phase 8-15 checksum entries passed. Original SQLite, WAL, SHM, frontend dependency manifest and lockfile matched the private backup |

All seven case views returned HTTP 200. Findings by case were 135 rolling, 133 normal, 143 single disruption, 179 compound, 242 congestion, 108 opposing and 135 maintenance. Findings include projections and are not operational incident counts. The rolling example showed 20 trains and two occupied blocks. Runtime forecasts were available at both entry snapshots. The closure trial completed 20 of 20 trains for EDD. The reviewed maintenance plan preserved a mandatory synthetic closure.

Chrome tested an invalid override and a valid replacement based on a second validated option. The backend independently recalculated its verdict. Previously existing regressions exercise unavailable providers and unsafe fallback rejection. The new gateway tests also force a failed gate and assert that no options escape. Historical metrics come from saved Phase 8 and 10-15 evidence. GNN accuracy did not yield superior scheduling and masked PPO underperformed EDD.

## Boundaries and limitations

The console polls for changes every ten seconds. It does not advance the authoritative synthetic clock automatically. Only the lab plays hypothetical events. The schematic layout is specific to the seeded corridor. The maintenance form supports one mandatory full block closure per request. The backend retains the richer multi-request and reduced-capacity contract. Plan overrides use editable structured JSON. Audit export builds a file in browser memory. Sessions require fresh authentication after a server restart. The development account registration workflow is local only. Browser checks covered desktop Chrome and a tablet viewport, not other browser engines or physical devices.

The server performs no physical operations. A controller receipt records an advisory opinion only. No Phase 17 study was launched.

## Actual browser captures

![01-dashboard](screens16/01-dashboard.png)

![02-conflicts](screens16/02-conflicts.png)

![03-recommendations](screens16/03-recommendations.png)

![04-simulation](screens16/04-simulation.png)

![05-predictions](screens16/05-predictions.png)

![06-maintenance](screens16/06-maintenance.png)

![07-audit](screens16/07-audit.png)

![08-analytics](screens16/08-analytics.png)

![09-tablet](screens16/09-tablet.png)
