"""Authenticated read-only reports. The legacy /conflicts router remains separate."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.conflicts import Classification, Kind, Policy, Report
from app.domain.dispatch_plan import DispatchPlan
from app.domain.infrastructure import Contract
from app.services.conflicts.detector import detect
from app.services.conflicts.graph import serialize
from app.services.conflicts.reconciliation import compare
from app.services.twin import repository

router = APIRouter(prefix="/scenarios/{scenario_id}/conflicts",
                   dependencies=[Depends(require_controller)], tags=["Canonical conflicts"])


class Evaluation(Contract):
    plan: DispatchPlan | None = None
    policy: Policy = Policy()


def context(scenario_id: str, horizon: int | None = Query(None, gt=0),
            version: int | None = Query(None, gt=0), db: Session = Depends(get_db)):
    scenario = repository.scenario_for(db, scenario_id)
    head = repository.current(db, scenario_id)
    state = repository.historical(db, scenario_id, version) if version is not None else head
    return scenario, state, horizon, head


def evaluate_report(ctx, options):
    scenario, state, horizon, head = ctx
    limit = horizon or (options.plan.horizon if options.plan else scenario.config.horizon)
    try:
        return detect(scenario, state, limit, options.plan, options.policy)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def filtered(ctx=Depends(context), conflict_type: Kind | None = None, resource: str | None = None,
             train: str | None = None, min_severity: int = Query(0, ge=0, le=100),
             source: Classification | None = None):
    report = evaluate_report(ctx, Evaluation())
    rows = tuple(c for c in report.conflicts if (not conflict_type or c.kind == conflict_type)
                 and (not resource or c.resource == resource) and (not train or train in c.train_ids)
                 and c.severity >= min_severity and (not source or c.source == source))
    return report.model_copy(update={"conflicts": rows}), report.stale(ctx[3])


@router.get("")
def list_conflicts(result=Depends(filtered)):
    report, stale = result
    return {**report.model_dump(), "stale": stale}


@router.get("/graph")
def conflict_graph(result=Depends(filtered)):
    report, stale = result
    return {**serialize(report), "dependencies": report.dependencies, "coverage": report.coverage, "stale": stale}


@router.post("/evaluate")
def evaluate(options: Evaluation | DispatchPlan, ctx=Depends(context)):
    if isinstance(options, DispatchPlan):
        options = Evaluation(plan=options)
    report = evaluate_report(ctx, options)
    return {**report.model_dump(), "graph": serialize(report), "stale": report.stale(ctx[3])}


@router.post("/compare")
def comparison(options: Evaluation | DispatchPlan, ctx=Depends(context)):
    if isinstance(options, DispatchPlan):
        options = Evaluation(plan=options)
    if options.plan is None:
        raise HTTPException(422, "Supply a hypothetical plan")
    after = evaluate_report(ctx, options)
    s, state, _, head = ctx
    before = detect(s, state, after.horizon, policy=options.policy)
    return {**compare(before, after), "stale": after.stale(head)}


@router.get("/{conflict_id}")
def detail(conflict_id: str, result=Depends(filtered)):
    report, stale = result
    for c in report.conflicts:
        if c.conflict_id == conflict_id:
            return {**c.model_dump(), "stale": stale}
    raise HTTPException(404, "Unknown conflict for this view")
