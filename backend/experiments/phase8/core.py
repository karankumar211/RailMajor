import hashlib
import json
import os
import tempfile
from pathlib import Path
from collections import Counter
from time import perf_counter as clock
from typing import get_args
from ortools.sat.python import cp_model as cp
from app.services.optimization.service import (Config, Model, check_input, dispatch, POLICIES,
    solve, validate, extract, evidence, digest, First)
from app.services.enrichment import derive, generate_scenario
from app.domain.scenario import Configuration, Family
from app.services.twin.reducer import replay
from experiments.digital_twin_stress import sequence, semantic_axes
from .model import Tight

ROOT = Path(__file__).parent
H = 86400


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def save(path, data, raw=False):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data if raw else encode(data))
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def scenario(seed, variant=False):
    family = get_args(Family)[seed % 6]
    options = dict(spacing=460, headway=90, block_speed_kmh=110) if variant else {}
    return derive(generate_scenario(Configuration(seed=seed, family=family, **options)))


def case(seed, variant=False):
    d = scenario(seed, variant)
    s = d.scenario
    stage = ("initialize", "initialize", "release", "hold_start", "enter",
             "initialize", "initialize", "exit", "enter", "hold_start")[seed//6 % 10]
    events = []
    for e in sequence(s, f"trial-{seed}"):
        events.append(e)
        if e.kind == stage:
            break
    if seed % 60 == 42:  # normal, after first block
        t = s.trains[0]
        def append(kind, at, resource):
            events.append(e.model_copy(update=dict(kind=kind, time=at, expected_version=len(events),
                event_id=f"e{len(events)}", payload=e.payload.model_copy(update={"resource_id": resource}))))
        for i, arc in enumerate(t.route[1:], 1):
            block = next(a.block for a in s.arcs if a.id == arc)
            append("enter", t.stops[i].departure+1, block)
            append("exit", t.stops[i+1].arrival+1, block)
        append("complete", events[-1].time+s.config.dwell, t.stops[-1].platform)
    return s, replay(s, events), tuple(events), d.policy


def assess(args, plan, v):
    s, st, events, p = args
    if not v:
        return dict(verdict="NONE", cost=None)
    m = v.metrics
    ok = (v.verdict == "VALID" and v.snapshot_fingerprint == st.snapshot_fingerprint
          and v.policy_fingerprint == digest(p.model_dump()) and m.full_scope
          and m.completed == len(s.trains) and plan.horizon == H)
    row = dict(verdict=v.verdict, record=v.validation_id, candidate=v.candidate_fingerprint,
               cost=m.weighted_delay if ok else None, metrics=m.model_dump(exclude={"arrivals"}))
    if v.verdict != "VALID":
        row["report"] = v.model_dump(mode="json")
    if ok:
        row["utilization"] = evidence(s, st, plan, v, None)["utilization"]
        arrivals = {a.train: a for a in m.arrivals}
        waits = {x.train_id: sum(max(0, u.end-max(st.simulation_time, u.start))
                                 for u in x.holds) for x in plan.trains}
        row["trains"] = [[t.train_class, max(0, (a.actual if a.actual is not None else a.proposed)
                           - a.scheduled), waits[t.id]] for t in s.trains for a in [arrivals[t.id]]]
    return row


def portfolio(args, names=POLICIES):
    base, plans = {}, {}
    for name in names:
        start = clock()
        a = dispatch(*args, H, name)
        row = assess(args, a["plan"], a["report"])
        row.update(status=a["status"], times_ms=a["times_ms"], seconds=clock()-start)
        if row["cost"] is not None:
            plans[name] = a["plan"]
        else:
            row["reason"] = str(a["diagnostics"])
        base[name] = row
    return base, plans, min(plans, key=lambda k: (base[k]["cost"], k), default=None)


def trial(args, portfolio_data, version=2, warm="BEST", seconds=2., det=.005, workers=1, presolve=False):
    start = clock()
    s, st, events, p = args
    base, plans, best = portfolio_data
    cfg = Config(horizon=H, seconds=seconds, deterministic=det, workers=workers, warm=warm)
    hist = check_input(*args, cfg)
    checked = clock()
    hint = best if warm == "BEST" else warm
    plan = plans.get(hint)
    cls = Tight if version == 2 else Model
    model = cls(s, st, p, cfg, hist, plan)
    built = clock()
    probe_status = "NONE"
    if plan:
        probe = cp.CpSolver()
        probe.parameters.num_search_workers = 1
        probe.parameters.max_time_in_seconds = .25
        probe.parameters.fix_variables_to_their_hinted_value = True
        if (len(model.m.proto.solution_hint.vars) == len(model.m.proto.variables)
                and probe.solve(model.m) in (cp.OPTIMAL, cp.FEASIBLE)
                and probe.objective_value == base[hint]["cost"]):
            probe_status = "VERIFIED"
        else:
            probe_status = "REJECTED"
            model.m.clear_hints()
    verified = clock()
    proto = model.m.proto
    row = dict(version=f"rail-cpsat-{version}", config=cfg.model_dump(), presolve=presolve,
               hint=hint, probe=probe_status, hint_cost=base[hint]["cost"] if plan else None,
               counts=model.counts(), variables=dict(Counter(x.name for x in proto.variables)),
               widths=sum(x.domain[-1]-x.domain[0] for x in proto.variables),
               model=sha(proto.SerializeToString(deterministic=True)),
               lower=getattr(model,"floor",0), individual=getattr(model,"individual",0))
    if any(row["lower"] > base[k]["cost"] for k in plans):
        raise ValueError("bound exceeds validated schedule")
    if presolve:
        solver = cp.CpSolver()
        solver.parameters.max_time_in_seconds = seconds
        solver.parameters.max_deterministic_time = det
        solver.parameters.num_search_workers = workers
        solver.parameters.random_seed = cfg.seed
        solver.parameters.linearization_level = 0
        cb = First()
        status = solver.status_name(solver.solve(model.m, cb))
        stats = dict(native=status, first=cb.seconds, wall=solver.wall_time,
                     deterministic=solver.response_proto.deterministic_time, branches=solver.num_branches,
                     objective=solver.objective_value if cb.seconds is not None else None)
    else:
        solver, stats = solve(model, cfg)
    row.update(stats)
    row["reported_bound"] = solver.best_objective_bound
    solved = clock()
    candidate = extract(model, solver) if stats["native"] in ("FEASIBLE","OPTIMAL") else None
    extracted = clock()
    report = validate(s, st, candidate, p, events, H) if candidate else None
    validated = clock()
    row.update(assess(args, candidate, report))
    if candidate and (row["cost"] != row["objective"] or row["lower"] > row["objective"]):
        row["defect"] = True
        row["cost"] = None
    spent = sum(v["seconds"] for v in base.values())
    hint_time = spent if warm == "BEST" else base.get(warm, {}).get("seconds", 0)
    elapsed = clock()-start
    fallback = best is not None and (row["cost"] is None or row["cost"] > base[best]["cost"])
    row.update(preflight=checked-start, build=built-checked, verification=verified-built,
               extraction=extracted-solved, validation=validated-extracted, hint_time=hint_time,
               raw_seconds=elapsed+hint_time, system_seconds=elapsed+spent,
               fallback=best if fallback else None, selected=base[best]["cost"] if fallback else row["cost"])
    return row
