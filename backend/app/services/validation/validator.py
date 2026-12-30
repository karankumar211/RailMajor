"""Pure assessment. A matching hash from an untrusted caller is never sufficient."""
from app.domain.scenario import Scenario
from app.domain.state import Snapshot
from app.domain.events import Event
from app.domain.dispatch_plan import DispatchPlan
from .contracts import Audit, CATEGORIES, VERSION, Coverage, ValidationPolicy, ValidationReport, digest
from . import integrity, routes, timing, resources, objective


def report(a, history, metrics):
    coverage = []
    for category in CATEGORIES:
        levels = {i.classification for i in a.issues if i.category==category}
        status = ("FAILED" if levels & {"hard","soft"} else "UNASSESSED" if levels else
                  "PASSED" if category in a.checked else "NOT_APPLICABLE")
        coverage.append(Coverage(category=category,status=status,mandatory=category!="objective"))
    verdict = ("INVALID" if any(i.classification=="hard" for i in a.issues) else
               "INDETERMINATE" if any(i.classification=="missing" for i in a.issues) else "VALID")
    data = dict(scenario_id=a.state.scenario_id, fingerprint=a.s.fingerprint,
                state_version=a.state.state_version, snapshot_fingerprint=a.state.snapshot_fingerprint,
                candidate_fingerprint=digest(a.plan.model_dump()), policy_fingerprint=digest(a.policy.model_dump()),
                history_fingerprint=digest([e.model_dump() for e in history]),validator_version=VERSION,
                start=a.now,horizon=a.end,verdict=verdict,coverage=[x.model_dump() for x in coverage])
    return ValidationReport(**data,validation_id=digest(data),metrics=metrics,violations=a.issues,
                            passed=[x.category for x in coverage if x.status=="PASSED"],
                            failed=[x.category for x in coverage if x.status=="FAILED"],
                            unassessed=[x.category for x in coverage if x.status=="UNASSESSED"])


def validate(scenario: Scenario, state: Snapshot, plan: DispatchPlan, policy: ValidationPolicy,
             history: tuple[Event,...], horizon: int) -> ValidationReport:
    a = Audit(scenario,state,plan,policy,horizon)
    integrity.check(a,history)
    routes.check(a)
    timing.check(a)
    resources.check(a)
    return report(a,history,objective.evaluate(a))


def verify(record, *inputs):
    fresh = validate(*inputs)
    return fresh.verdict=="VALID" and fresh==record


def compare_findings(record, conflicts):
    if (record.scenario_id,record.snapshot_fingerprint,record.horizon)!=(
            conflicts.scenario_id,conflicts.snapshot_fingerprint,conflicts.horizon):
        raise ValueError("Different assessment context")
    return dict(conflicts=len(conflicts.conflicts),verdict=record.verdict,
                hard_codes=tuple(i.code for i in record.violations if i.classification=="hard"))
