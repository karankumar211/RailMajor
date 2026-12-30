# Phase 15 | Advisory decisions and replay

[API](AUDIT_API.md) | [Measured results and verification](AUDIT_REPORT.md)

```mermaid
flowchart TD
 A[Controller bearer authentication] --> B[Validate request and idempotency key]
 B --> C[Hybrid generation or maintenance planning]
 C --> D[Acquire SQLite writer lock and check head]
 B --> E[Load controller-owned presentation]
 E --> F[Compare current snapshot and replay journal]
 F --> G[Trusted policy and independent validation]
 D --> H[Append presentation or failure]
 G --> I[Append decision or failure]
 H --> J[Immutable decision_events chain]
 I --> J
 K[External trusted checkpoint] --> L[Check every sequence, link and digest]
 J --> L
 L --> M[Rebuild state from historical events]
 M --> N[Review original recommendations and decisions]
```

## Storage and atomicity

The SQLAlchemy Core extension uses its own Alembic script directory, audit.ini and decision_revision table. It requires the existing p3_001 schema in the same SQLite database. Keeping the extension independent preserves the frozen Phase 8 source identity and earlier migration history. The forward-only revision p15_001 creates decision_events and three triggers. Updating and deleting rows fail. The insert trigger requires the next sequence and previous digest and rejects duplicate tokens and digests, including SQLite replacement conflicts. The writer checks trigger presence, columns and revision. A frozen Entry is the read contract.

BEGIN IMMEDIATE serializes competing writers before reading the head. A successful decision is the committed audit row itself. No second decision table or external side effect can become inconsistent. An exception rolls back the entire transaction. Dispatch generation occurs outside the write lock. Presentation checks the head again inside it. Decisions check the controller, originating display, selected ID, scenario, replayed journal, snapshot and version while holding the lock. Modified schedules require a reason. Caller objectives are discarded and generation metadata normalized before independent scoring. Both raw attempts and evaluated plans are retained. Maintenance review reconstructs the hypothetical branch and checks mandatory work. No acceptance of maintenance is exposed.

Idempotency token = SHA-256 of the canonical pair [authenticated user ID, key]. Request digests include the operation and typed payload. Same token and payload returns the original receipt. Different payload conflicts. New keys can record subsequent advisory opinions. A duplicate receipt describes its original snapshot. It provides no fresh clearance.

## Hash specification v1

Let C be UTF-8 Python JSON with sorted object keys, original array order, compact separators, unescaped Unicode and no nonfinite floats. The body B is the canonical JSON string containing the version, UTC timestamp, controller ID, request digest, event kind, scenario ID, snapshot fingerprint, presentation, selection, reason, validation and context. Nullable fields express inapplicable evidence. Context includes scenario inputs, journal, policy and state version.

```text
H_0 = 64 ASCII zeroes
H_i = SHA256(C([i, token_i, H_(i-1), B_i])).hexdigest()
```

The body is a JSON string within the hash input. CSV preserves this string exactly. JSON exposes its parsed fields. Verification reads in ascending sequence order and reports discontinuities, link errors, digest errors and checkpoint mismatches. Reordering physical SQLite pages has no semantic meaning. A gap can identify a missing position without establishing which administrative action caused it.

## Trust boundary

Obtain a verified sequence and current hash at a known-good point through GET /checkpoint. Archive the JSON independently with a trusted custodian. Provide a read-only copy to the verifier via RAILOPT_AUDIT_CHECKPOINT, outside the database writer's control. Verification checks that prefix while allowing subsequent appends. Missing or malformed configured files fail closed. Without a trusted external reference a consistent truncated prefix passes internal checks. A valid pin covers its prefix only. Later truncation above the pin may be invisible. Rotate pins after independently verifying the new prefix and retain prior pins.

An administrator able to change triggers, records and checkpoints can rewrite the entire history. Hashes alone cannot prove author identity independently of the authentication service or establish that someone actually saw a response. Display means a committed server presentation. Old preview endpoints remain read-only and unaudited. This extension provides no signaling, work authorization, twin mutation or physical execution.

Historical replay reconstructs the archived scenario and journal with the existing reducer and compares version and fingerprint. It returns the original evidence, validation and decision, avoiding nondeterministic solver reruns. Review requires compatible historical schemas and reducer semantics. Full verification scales with stored bytes. Single-writer contention, large evidence copies, sensitive export handling and long-term retention require further operational design.
