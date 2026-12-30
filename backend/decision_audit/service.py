"""Capture immutable presentations and revalidate decisions under the writer lock."""
from typing import Literal
from pydantic import Field, model_validator
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from app.domain.infrastructure import Contract, Positive, ID
from app.domain.dispatch_plan import DispatchPlan
from app.domain.events import Event
from app.domain.scenario import Scenario
from app.services.twin import repository
from app.services.twin.reducer import replay
from app.services.enrichment import trusted
from hybrid import api as hybrid
from maintenance import api as maintenance
from . import ledger as log


class Decision(Contract):
    display: Positive
    action: Literal["accepted", "rejected", "modified", "maintenance_reviewed"]
    selected: ID
    reason: str | None = Field(default=None, max_length=1000)
    plan: DispatchPlan | None = None

    @model_validator(mode="after")
    def valid_override(self):
        if (self.action == "modified") != (self.plan is not None):
            raise ValueError("Only modifications require a plan")
        if self.plan and not (self.reason or "").strip():
            raise ValueError("Explain the override")
        return self


def context(db, key, work):
    s = repository.scenario_for(db, key)
    state = repository.current(db, key)
    history = tuple(Event.model_validate_json(e.body) for e in repository.journal(db,key,state.state_version))
    policy = maintenance.research_policy(s) if work else trusted(s,"research-1")
    if replay(s,history) != state:
        raise log.Conflict("Journal mismatch")
    return s,state,history,policy


def capture(args):
    s, state, history, policy = args
    return dict(scenario=s.model_dump(mode="json"), history=[e.model_dump(mode="json") for e in history],
                policy=policy.model_dump(mode="json"), version=state.state_version)


def display(db, user, key, token, query):
    owner = user.user_id
    work = isinstance(query, maintenance.Query)
    request = log.digest(["maintenance" if work else "hybrid", key, query.model_dump(mode="json")])
    if not log.verify(db)["valid"]:
        raise log.Conflict("Damaged audit chain")
    existing = log.lookup(db,owner,token,request)
    db.rollback()
    if existing:
        return existing
    stale = False
    try:
        generate = maintenance.process if work else hybrid.request
        result = jsonable_encoder(generate(key,user,db,query) if work else generate(db,key,user,query))
    except HTTPException as exc:
        if exc.status_code != 409:
            raise
        result, stale = {}, True
    db.rollback()
    with log.transaction(db):
        if not log.verify(db)["valid"]:
            raise log.Conflict("Damaged audit chain")
        args = context(db,key,work)
        state = args[1]
        stale |= (query.snapshot,query.version) != (state.snapshot_fingerprint,state.state_version)
        if stale:
            result = {}
        kind = "stale_rejection" if stale else "displayed" if result.get("options") else "validation_failure"
        evidence = {o["id"]:o["validation_id"] for o in result.get("options",[])}
        return log.append(db,owner,token,request,kind,key,state.snapshot_fingerprint,result,evidence,
                          context=capture(args), query=query.model_dump(mode="json"), maintenance=work)


def evaluate(args, display, option, replacement=None):
    plan = DispatchPlan.model_validate(option["plan"])
    if replacement:
        # Discard caller-supplied objective and generation claims.
        plan = replacement.model_copy(update=dict(objectives=(), algorithm="controller", generation_status="modified"))
    if display["maintenance"]:
        program = maintenance.Program.model_validate(display["query"]["program"])
        requests = maintenance.prepare(args,program)
        args, windows = maintenance.branch(args,requests,[w["start"] for w in option["windows"]])
        maintenance.verify_work(requests,windows,args[0],plan)
    hybrid.check(args)
    report, reason = hybrid.gate(args,plan)
    if not replacement and report.validation_id != option["validation_id"]:
        reason = "EVIDENCE_MISMATCH"
    return dict(report=report.model_dump(mode="json"), evaluated_plan=plan.model_dump(mode="json"), failure=reason)


def decide(db, owner, token, q):
    body = q.model_dump(mode="json")
    request = log.digest(["decision",body])
    with log.transaction(db):
        if not log.verify(db)["valid"]:
            raise log.Conflict("Damaged audit chain")
        existing = log.lookup(db,owner,token,request)
        if existing:
            return existing
        item = log.fetch(db,q.display)
        if not item or (d := item.unpack())["controller"] != owner or d["kind"] != "displayed":
            raise HTTPException(404,"Unknown presentation")
        if d["maintenance"] != (q.action == "maintenance_reviewed"):
            raise HTTPException(422,"Maintenance supports review only")
        option = next((o for o in d["presented"]["options"] if o["id"] == q.selected),None)
        if not option:
            raise HTTPException(422,"Option not presented")
        args = context(db,d["scenario"],d["maintenance"])
        state = args[1]
        kind, evidence = q.action, {"status":"not_requested"}
        if state.snapshot_fingerprint != d["snapshot"] or state.state_version != d["context"]["version"]:
            kind, evidence = "stale_rejection", {"expected":d["snapshot"],"actual":state.snapshot_fingerprint}
        elif kind != "rejected":
            try:
                evidence = evaluate(args,d,option,q.plan)
            except ValueError:
                evidence = {"failure":"INVALID_PLAN"}
            if evidence.get("failure"):
                kind = "validation_failure"
        return log.append(db,owner,token,request,kind,d["scenario"],state.snapshot_fingerprint,
                          d["presented"],evidence,q.selected,q.reason,display=q.display,
                          attempted=body, context=capture(args), maintenance=d["maintenance"])


def historical(db, sequence):
    if not log.verify(db)["valid"]:
        raise log.Conflict("Damaged audit chain")
    item = log.fetch(db,sequence)
    if not item:
        raise HTTPException(404,"Unknown event")
    event = item.unpack()
    c = event["context"]
    scenario = Scenario.model_validate(c["scenario"])
    history = tuple(Event.model_validate(e) for e in c["history"])
    state = replay(scenario,history)
    if state.snapshot_fingerprint != event["snapshot"] or state.state_version != c["version"]:
        raise log.Conflict("Historical snapshot mismatch")
    display = log.fetch(db,event["display"]).unpack() if "display" in event else event
    return dict(advisory=True, event=event, presentation=display["sequence"], snapshot=dict(state.model_dump(mode="json"),snapshot_fingerprint=state.snapshot_fingerprint),
                original_snapshot=display["snapshot"])


