# Engineering constraints

1. RailOpt AI supports human review only. Never transmit commands to signals, interlocking, switches or train control.
2. Preserve user changes, account records, audit history and SQLite sidecars. Verify a private backup before data work. Restrict access to backups containing environment files.
3. Do not rewrite applied Alembic revisions or stamp populated databases. Test upgrades on disposable copies. Seek approval for baseline changes.
4. Never trust a client-supplied controller identity or self-assigned privileges. Keep secrets out of logs, source, examples and browser bundles.
5. Use isolated tests and locked dependencies. Count test cases separately from assertions, messages and experiments. Report failures and unresolved constraints.
6. Treat heuristic feasibility labels and synthetic predictions as unverified. A recorded decision does not prove operational clearance.
7. Keep the React and FastAPI applications. Obtain approval before starting the next phase.
