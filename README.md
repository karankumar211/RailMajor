# RailOpt AI | Classroom launch

Double-click **Start RailOpt.cmd** in this folder. Keep the server window open. The launcher uses the project Python 3.12 environment, reuses a running instance and opens http://127.0.0.1:8016/ after checking the homepage, database and protected API. No separate backend command, activation or Vite server is needed. The presentation reuses the built frontend. After changing frontend code, stop the server and run Start-RailOpt.ps1 to rebuild.

If the machine blocks a required dependency, open **Offline Demo.html** in the railopt-ai folder. This is a static walkthrough of real screenshots.

# RailOpt AI

RailOpt AI is a local railway scheduling research application. A controller can inspect a synthetic network, compare feasible timetables, study unexpected disruptions, review maintenance windows and replay recorded decisions.

**Advisory only.** No component authorizes movement, operates signalling or connects to an interlocking. All measured outcomes are synthetic.

![Controller dashboard](docs/screens18/01-dashboard.png)

## How it works

~~~mermaid
flowchart LR
  A[Scenario and policy] --> B[Event journal and twin]
  B --> C[Conflict graph]
  C --> D[Five rules and CP-SAT]
  C --> E[GNN and PPO proposals]
  E --> D
  D --> F[Independent validation]
  F --> G[Rank distinct options]
  G --> H[Controller review and audit]
  B --> I[SimPy trials]
  B --> J[Maintenance branches]
  J --> F
  B --> K[ETA and uncertainty]
  K --> H
~~~

React and Vite serve the workspace through FastAPI. SQLAlchemy and Alembic manage local SQLite storage. NetworkX represents conflicts. OR-Tools solves bounded scheduling models. SimPy runs discrete events. Scikit-learn, XGBoost, PyTorch Geometric and MaskablePPO support the prediction and policy studies.

## Final held-out study

600 scenarios, six families and 20 trains per case. Lower weighted delay is better.

| Planner | Mean priority-seconds | Available |
|---|---:|---:|
| EDD | 549,065.29 | 600 |
| Best of five | 540,605.47 | 600 |
| Conventional CP-SAT | 540,015.49 | 599 |
| Conventional multi-hint | 539,978.96 | 600 |
| Hybrid | 532,249.98 | 600 |

Hybrid saved 3.06% versus EDD and 1.43% versus the conventional multi-hint control. Neither assisted solver alone beat EDD on average. All 1,800 returned plans revalidated. No solve proved optimality. Passenger and Rajdhani mean delays increased. A separate simulation study saw ten fixed-schedule stalls under hidden disruptions. These experiments cannot predict field performance.

![Final research analytics](docs/screens18/08-analytics.png)

## Windows quick start

Use Windows PowerShell with Python 3.12 x64 and Node.js 24. On a fresh checkout, run the following from the repository root. The CPU wheel index supplies the pinned PyTorch build. Keep all experiment directories available to Vite.

~~~powershell
py -3.12 -m venv backend\.venv312
.\backend\.venv312\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu --no-deps torch==2.8.0+cpu
.\backend\.venv312\Scripts\python.exe -m pip install -r backend\requirements-dev.lock
Push-Location frontend
npm.cmd ci
Pop-Location
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-RailOpt.ps1
~~~

For an already configured checkout run only the last command. Wait for startup, open [the local homepage](http://127.0.0.1:8016/) and select Launch Controller. Create a local test account. Stop with Ctrl+C.

The launcher builds the frontend, selects .console16/development.sqlite and runs both Alembic upgrades (default and audit.ini) before serving the application. On a fresh store it initializes the schema and seeds synthetic scenarios. Restarting keeps accounts and decisions but rotates the JWT secret. Sign in again. Never run migrations against the historical railopt.db or commit secrets, local stores or sidecars.

## Verification and reproduction

~~~powershell
Push-Location frontend
npm.cmd run lint
npm.cmd run build
Pop-Location
Push-Location backend
.\.venv312\Scripts\python.exe -m pytest -q --tb=short
$env:RAILOPT_RELEASE_CHECK = "1"
.\.venv312\Scripts\python.exe -m experiments.phase17.browser
Pop-Location
~~~

The Chrome test needs port 8016 free and Chrome installed. It creates a temporary database and refreshes docs/screens18. Use a disposable copy when rerunning or regenerating research evidence. See the [study protocol and commands](docs/FINAL_EVALUATION.md), [verification record](docs/VERIFICATION.md) and [limitations](docs/RESEARCH_LIMITATIONS.md).

## Documentation

- [Demonstration guide](docs/DEMO.md) and [repository map](docs/REPOSITORY.md)
- [Academic project report](docs/academic/RailOpt_AI_Complete_Project_Report.pdf) and [editable Word version](docs/academic/RailOpt_AI_Complete_Project_Report.docx)
- [Architecture handbook](docs/academic/RailOpt_AI_Complete_Architecture_Handbook.pdf)
- [Teammate and viva guide](docs/academic/RailOpt_AI_Friend_Document.pdf)
- [Architecture](docs/ARCHITECTURE.md), [gateway API](docs/CONSOLE_API.md) and [development history](docs/ROADMAP.md)
