# RailOpt AI engineering guide

The Git root contains backend/ and frontend/. Read RULES.md, PROGRESS.md and docs/ARCHITECTURE.md before changing behavior. Check git status first and preserve local edits. Keep all outputs advisory.

Use backend/.venv312 and run python -m pytest -q from backend/. conftest.py selects a temporary database before application imports. Never point experiments, migrations or tests at the operator database. For the UI run npm run lint and npm run build in frontend/. Report the actual lint engine, test counts and warnings.

Record verification in PROGRESS.md. Keep phase boundaries explicit. No automatic commits, pushes, branch changes or removal of tracked database sidecars.
