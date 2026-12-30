from typing import Literal
from hashlib import sha256
import json
from pydantic import model_validator
from app.domain.infrastructure import Contract, ID, Seconds, Interval
from app.domain.conflicts import Junction, Policy, Separation
from app.domain.dispatch_plan import Violation
from app.domain.state import StateKey

VERSION = "validation-1"
CATEGORIES = ("scenario", "state", "completeness", "capacity", "headway", "route",
              "compatibility", "timing", "occupation", "junction", "disruption", "holding",
              "horizon", "objective")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


class Crossing(Junction):
    clearance: Seconds | None = None


class ValidationPolicy(Contract):
    headways: tuple[Separation, ...] = ()
    junctions: tuple[Crossing, ...] = ()
    require_length: bool = True
    continued: Literal["prohibit", "permit", "evidence"] = "prohibit"

    @model_validator(mode="after")
    def unique(self):
        Policy(headways=self.headways)
        if len({j.resource for j in self.junctions}) != len(self.junctions):
            raise ValueError("Duplicate junction policy")
        return self


class Evidence(Contract):
    train: ID
    resource: ID
    start: Seconds
    end: Seconds
    direction: str
    movement: tuple[str, str] | None = None
    source: Literal["candidate", "current", "history"] = "candidate"


class Issue(Violation):
    category: str
    classification: Literal["hard", "missing", "soft"]
    required: str
    proposed: str
    magnitude: float | None = None
    evidence: tuple[Evidence, ...] = ()


class Coverage(Contract):
    category: str
    mandatory: bool
    status: Literal["PASSED", "FAILED", "NOT_APPLICABLE", "UNASSESSED"]


class Arrival(Contract):
    train: ID
    scheduled: Seconds
    actual: Seconds | None
    proposed: Seconds | None


class Metrics(Contract):
    arrivals: tuple[Arrival, ...]
    total_delay: int | None
    weighted_delay: int | None
    maximum_delay: int | None
    mean_delay: float | None
    completed: int
    deferred: int
    total_holding: int
    maximum_holding: int
    throughput_per_hour: float | None
    unfinished: tuple[ID, ...]
    full_scope: bool


class ValidationReport(StateKey):
    validation_id: str
    snapshot_fingerprint: str
    candidate_fingerprint: str
    policy_fingerprint: str
    history_fingerprint: str
    validator_version: str
    start: Seconds
    horizon: Seconds
    verdict: Literal["VALID", "INVALID", "INDETERMINATE"]
    coverage: tuple[Coverage, ...]
    passed: tuple[str, ...]
    failed: tuple[str, ...]
    unassessed: tuple[str, ...]
    violations: tuple[Issue, ...]
    metrics: Metrics
    assumptions: tuple[str, ...] = ("half-open seconds", "unit demand", "fixed route",
                                    "junction nested at arrival")
    limitations: tuple[str, ...] = ("finite horizon only", "no deadlock or safety guarantee",
                                    "unfinished trains require reassessment")


class Audit:
    """Mutable scratch space local to one invocation."""
    def __init__(self, scenario, state, plan, policy, horizon):
        self.s, self.state, self.plan, self.policy = scenario, state, plan, policy
        self.now, self.end = state.simulation_time, horizon
        self.resources = {r.id:r for r in scenario.resources}
        self.arcs = {a.id:a for a in scenario.arcs}
        self.stations = {x.id:x for x in scenario.stations}
        self.positions = {p.train_id:p for p in state.positions}
        self.plans = {p.train_id:p for p in plan.trains}
        self.specs = {j.resource:j for j in policy.junctions}
        self.uses, self.issues = [], []
        self.arrivals = {}
        self.checked = {"scenario", "state", "completeness", "horizon"}
        self.current = {o.train_id:(r.resource_id,o.entered) for r in state.resources for o in r.occupants}

    def issue(self, category, code, required, proposed, rows=(), train=None, resource=None,
              level="hard", magnitude=None, segment=None):
        rows = tuple(rows)
        names = sorted({u.train for u in rows} | ({train} if train else set()))
        ids = sorted({u.resource for u in rows} | ({resource} if resource else set()))
        span = None
        if rows:
            left, right = max(u.start for u in rows), min(u.end for u in rows)
            if left >= right:
                left, right = min(u.start for u in rows), max(u.end for u in rows)
            if left < right:
                span = Interval(start=left, end=right)
        text = f"{code.replace('_', ' ').capitalize()} for {', '.join(names + ids) or 'plan'}. Required {required}, supplied {proposed}."
        self.issues.append(Issue(category=category, code=code, classification=level, train_ids=names,
                                 resource_ids=ids, required=str(required), proposed=str(proposed),
                                 explanation=text, evidence=rows, interval=Interval(start=segment[0],end=segment[1]) if segment else span, magnitude=magnitude))
