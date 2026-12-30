# Controller audit API v1

Use the separate FastAPI app decision_audit.api:app on an isolated synthetic SQLite copy. From backend with the existing virtual environment, set DATABASE_URL explicitly to that copy, ENVIRONMENT=testing, ENABLE_DEMO=false and a private JWT_SECRET. Apply the core Alembic head then the audit extension. Never use the original database or its sidecars.

```powershell
.\.venv312\Scripts\python.exe -m alembic upgrade head
.\.venv312\Scripts\python.exe -m alembic -c audit.ini upgrade head
.\.venv312\Scripts\python.exe -m uvicorn decision_audit.api:app
```

All routes below use /api/v1/audit and an existing controller bearer token. POST requires Idempotency-Key of 1 to 100 letters, digits, dots, underscores or hyphens. Preserve the same key across retries. Extra request fields are forbidden.

| Method | Path | Operation |
|---|---|---|
| POST | /scenarios/{scenario_id}/display | Generate and archive a [hybrid scope](HYBRID_API.md) or [maintenance query](MAINTENANCE_API.md) |
| POST | /decisions | Record a decision against a presentation owned by this controller |
| GET | /history | Chronological event pages for controllers |
| GET | /verify | Full-chain result with valid, anchored, errors, sequence and current |
| GET | /checkpoint | Verified sequence and hash to archive externally |
| GET | /replay/{sequence} | Original event, reconstructed snapshot and original presentation reference |
| GET | /export/json | Verified JSON page |
| GET | /export/csv | Verified canonical evidence CSV page |

Example decision using the display receipt sequence and a presented option ID.

```json
{"display":1,"selected":"replace-with-option-id","action":"accepted"}
```

Actions are accepted, rejected, modified and maintenance_reviewed. Only modified takes plan (full DispatchPlan), plus mandatory nonblank reason of up to 1000 characters. Only maintenance_reviewed can select a maintenance option. Decision receipts expose advisory=true, executed=false, sequence, current, kind, presented, validation, selected and reason. Check kind before interpreting the result.

Missing credentials return 401 and wrong roles 403. Missing or foreign displays return 404. Staleness returns 409 and persists stale_rejection. Invalid evaluated plans return 422 and persist validation_failure. A generation result without eligible options also uses validation_failure, with the detailed generation result retained. Malformed requests, unknown selections, missing explanations and idempotency conflicts can fail before an event is created. Busy generation can return 429.

Use after (exclusive sequence, default 0) and limit (1 to 100, default 20 history or 100 export). History supplies next_after. Continue export with the last sequence until empty. For a fixed prefix capture a checkpoint first and retain only records through its sequence. CSV columns are sequence, token, previous, current and body. Full plans can exceed default spreadsheet and CSV field sizes. For Python readers set csv.field_size_limit to a suitable size before parsing. Treat every export as sensitive.

Controllers can inspect the shared history. Only the presenting controller can create a decision on that display. The history route is a raw inspection view. Use verify before relying on it. [Checkpoint custody and hash format](AUDIT_ARCHITECTURE.md) apply.
