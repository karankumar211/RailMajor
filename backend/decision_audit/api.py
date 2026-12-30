"""Authenticated advisory workflow on a separately migrated SQLite research copy."""
import csv
import io
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import TransitionError
from hybrid.api import Scope
from maintenance.api import Query as Maintenance
from . import ledger, service

app = FastAPI(title="RailOpt advisory decision archive")
base = "/api/v1/audit"
Controller = Annotated[object, Depends(require_controller)]
DB = Annotated[Session, Depends(get_db)]
Token = Annotated[str, Header(alias="Idempotency-Key",pattern=r"^[a-zA-Z0-9._-]{1,100}$")]
Limit = Annotated[int, Query(ge=1,le=100)]
Cursor = Annotated[int, Query(ge=0)]


@app.exception_handler(ValueError)
def invalid(request, error):
    code = error.status if isinstance(error, TransitionError) else 409 if isinstance(error,ledger.Conflict) else 422
    return JSONResponse({"detail":"Audit conflict" if code==409 else "Unsupported request"},status_code=code)


def receipt(entry, response):
    row = entry.unpack()
    if row["kind"] == "stale_rejection":
        response.status_code = 409
    if row["kind"] == "validation_failure":
        response.status_code = 422
    return dict(advisory=True, executed=False, sequence=entry.sequence, current=entry.current,
                kind=row["kind"], presented=row["presented"], validation=row["validation"],
                selected=row["selected"], reason=row["reason"])


@app.post(base+"/scenarios/{scenario_id}/display")
def display(scenario_id:str, q:Scope | Maintenance, key:Token, response:Response, user:Controller, db:DB):
    return receipt(service.display(db,user,scenario_id,key,q),response)


@app.post(base+"/decisions")
def record(q:service.Decision, key:Token, response:Response, user:Controller, db:DB):
    owner = user.user_id
    db.rollback()
    return receipt(service.decide(db,owner,key,q),response)


@app.get(base+"/verify")
def verify(user:Controller, db:DB):
    return ledger.verify(db)


@app.get(base+"/checkpoint")
def checkpoint(user:Controller, db:DB):
    result = ledger.verify(db)
    if not result["valid"]:
        raise HTTPException(409,"Chain verification failed")
    return dict(sequence=result["sequence"], current=result["current"])


@app.get(base+"/history")
def history(user:Controller, db:DB, after:Cursor=0, limit:Limit=20):
    rows = [r.unpack() for r in ledger.rows(db,after,limit+1)]
    return dict(events=rows[:limit], next_after=rows[limit-1]["sequence"] if len(rows)>limit else None)


@app.get(base+"/replay/{sequence}")
def replay(sequence:int, user:Controller, db:DB):
    return service.historical(db,sequence)


@app.get(base+"/export/{format}")
def export(format:Literal["json","csv"], user:Controller, db:DB, after:Cursor=0, limit:Limit=100):
    if not ledger.verify(db)["valid"]:
        raise HTTPException(409,"Chain verification failed")
    records = list(ledger.rows(db,after,limit))
    if format == "json":
        return [e.unpack() for e in records]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["sequence","token","previous","current","body"])
    for e in records:
        writer.writerow([e.sequence,e.token,e.previous,e.current,e.body])
    return Response(out.getvalue(),media_type="text/csv")

