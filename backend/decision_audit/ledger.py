"""SQLite single-writer ledger. The event itself is the decision."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import re
from pathlib import Path

from sqlalchemy import Table, Column, MetaData, Integer, Text, select, text

events = Table("decision_events", MetaData(), Column("sequence", Integer, primary_key=True),
               Column("token", Text), Column("body", Text), Column("previous", Text), Column("current", Text))
ZERO = "0" * 64
KINDS = {"displayed", "accepted", "modified", "rejected", "maintenance_reviewed",
         "validation_failure", "stale_rejection"}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(value):
    return sha256(canonical(value).encode("utf8")).hexdigest()


@dataclass(frozen=True)
class Entry:
    sequence: int
    token: str
    body: str
    previous: str
    current: str

    def unpack(self):
        return dict(sequence=self.sequence, previous=self.previous, current=self.current,
                    token=self.token, **json.loads(self.body))


class Conflict(ValueError):
    pass


@contextmanager
def transaction(db):
    if db.in_transaction():
        raise RuntimeError("Use a clean audit session")
    with db.begin():
        db.execute(text("BEGIN IMMEDIATE"))
        check_schema(db.connection())
        yield


def rows(db, after=0, limit=None):
    query = select(events).order_by(events.c.sequence)
    if after is not None:
        query = query.where(events.c.sequence > after)
    if limit is not None:
        query = query.limit(limit)
    for row in db.execute(query):
        yield Entry(*row)


def fetch(db, sequence):
    row = db.execute(select(events).where(events.c.sequence == sequence)).first()
    return Entry(*row) if row else None


def lookup(db, controller, key, request):
    token = digest([controller, key])
    row = db.execute(select(events).where(events.c.token == token)).first()
    if row:
        item = Entry(*row)
        if item.unpack()["request"] != request:
            raise Conflict("Idempotency key already used")
        return item


def append(db, controller, key, request, kind, scenario, snapshot, presented, validation,
           selected=None, reason=None, **extra):
    if kind not in KINDS or not db.in_transaction():
        raise ValueError("Invalid event or transaction")
    existing = lookup(db, controller, key, request)
    if existing:
        return existing
    head = db.execute(select(events.c.sequence, events.c.current).order_by(events.c.sequence.desc()).limit(1)).first()
    n, prev = (head[0]+1, head[1]) if head else (1, ZERO)
    token = digest([controller, key])
    body = canonical(dict(version=1, timestamp=datetime.now(timezone.utc).isoformat(),
        controller=controller, request=request, kind=kind, scenario=scenario, snapshot=snapshot,
        presented=presented, selected=selected, reason=reason, validation=validation, **extra))
    current = digest([n, token, prev, body])
    db.execute(events.insert().values(sequence=n, token=token, previous=prev, body=body, current=current))
    return Entry(n, token, body, prev, current)


def verify(db, anchor=None):
    reference = os.environ.get("RAILOPT_AUDIT_CHECKPOINT")
    if reference and anchor is None:
        try:
            pin = json.loads(Path(reference).read_bytes())
            anchor = pin["sequence"], pin["current"]
            if type(anchor[0]) is not int or anchor[0] < 0 or not re.fullmatch("[a-f0-9]{64}",anchor[1]) or (anchor[0]==0 and anchor[1]!=ZERO):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise Conflict("Checkpoint unavailable") from exc
    prev, count, errors = ZERO, 0, []
    for item in rows(db,after=None):
        n = item.sequence
        if n != count+1:
            errors.append([count+1, "missing_or_reordered"])
        if item.previous != prev:
            errors.append([n, "link"])
        if not all(isinstance(x,str) for x in (item.token,item.previous,item.body,item.current)):
            errors.append([n,"encoding"])
            count,prev = n,ZERO
            continue
        if digest([n, item.token, item.previous, item.body]) != item.current:
            errors.append([n, "hash"])
        if anchor and n == anchor[0] and anchor[1] != item.current:
            errors.append([n, "checkpoint"])
        count, prev = n, item.current
    if anchor and count < anchor[0]:
        errors.append([anchor[0], "truncated"])
    return dict(anchored=bool(anchor and anchor[0]), valid=not errors, errors=errors, sequence=count, current=prev)




def check_schema(connection):
    guards = set(connection.exec_driver_sql(
        "SELECT lower(name) FROM sqlite_master WHERE type='trigger' AND tbl_name='decision_events'"
    ).scalars())
    if not {"audit_no_update", "audit_no_delete", "audit_next"} <= guards:
        raise Conflict("Missing audit protection")
    if connection.exec_driver_sql("SELECT version_num FROM decision_revision").scalars().all()!=["p15_001"]:
        raise Conflict("Unsupported audit revision")
    if set(connection.exec_driver_sql("SELECT * FROM decision_events LIMIT 0").keys()) != set(events.c.keys()):
        raise Conflict("Incomplete audit schema")
