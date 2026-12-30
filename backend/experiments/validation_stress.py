"""Timetable copies with no contention resolution. Generated verdicts are unlabelled."""
from collections import Counter
from pathlib import Path
from time import perf_counter
from typing import get_args
import json
from app.data.synthetic_generator import Configuration, generate_scenario
from app.domain.scenario import Family
from app.domain.dispatch_plan import DispatchPlan, TrainPlan
from app.services.twin.reducer import replay
from app.services.validation.validator import validate, ValidationPolicy
from .digital_twin_stress import sequence, stats
from .validation_cases import examples, use, Stop


def generated(i):
    family = get_args(Family)[i%6]
    s = generate_scenario(Configuration(seed=i,family=family))
    history = []
    target = ("initialize","hold_start","enter","arrive","release")[(i//6)%5]
    if target=="arrive" and len(s.trains[0].route)==1:
        target="complete"
    for event in sequence(s,f"sample-{i}"):
        history.append(event)
        if event.kind==target or target=="arrive" and event.kind=="exit":
            break
    state = replay(s,history)
    current = {o.train_id:o.entered for r in state.resources for o in r.occupants}
    blocks = {a.id:a.block for a in s.arcs}
    trains = []
    for t,p in zip(s.trains,state.positions):
        if p.lifecycle=="COMPLETED":
            trains.append(TrainPlan(train_id=t.id,status="ALREADY_COMPLETED",selected_route=(),
                                    planned_stops=(),occupations=()))
            continue
        rows, stops = [], []
        at = current.get(t.id,max(state.simulation_time,t.release+t.initial_delay))
        for j in range(p.stop_index,len(t.stops)):
            stop = t.stops[j]
            if j!=p.stop_index or p.lifecycle!="RUNNING":
                end = at + max(s.config.dwell,stop.departure-stop.arrival,1)
                stops.append(Stop(station=stop.station,platform=stop.platform,arrival=at,departure=end))
                rows.append(use(stop.platform,at,end))
                at=end
            if j<len(t.route):
                end = at+t.stops[j+1].arrival-stop.departure
                rows.append(use(blocks[t.route[j]],at,end))
                at=end
        trains.append(TrainPlan(train_id=t.id,status="COMPLETED",selected_route=t.route,
                                occupations=rows,planned_stops=stops))
    plan = DispatchPlan(scenario_id=state.scenario_id,fingerprint=s.fingerprint,state_version=state.state_version,
                        snapshot_fingerprint=state.snapshot_fingerprint,algorithm="timetable",
                        generation_status="fixture",horizon=s.config.horizon,trains=trains)
    return s,state,plan,ValidationPolicy(),tuple(history),plan.horizon


def run():
    start = perf_counter()
    counts = Counter(dict(attempted=0,completed=0,initial=0,intermediate=0,trains=0,occupations=0,
                          labelled_mismatches=0,false_valid=0,determinism=0,mutations=0,leakage=0,failures=0))
    types, hard, missing, families, generated_types, snapshots = (Counter() for _ in range(6))
    times, errors = [], []
    scenarios, candidates = set(),set()
    def assess(args,label=None):
        s,state,plan,policy,events,horizon = args
        before = (s.canonical(),state.model_dump_json(),plan.model_dump_json(),repr(events))
        t = perf_counter()
        r = validate(*args)
        times.append((perf_counter()-t)*1000)
        counts["determinism"] += int(r.model_dump_json()!=validate(*args).model_dump_json())
        counts["mutations"] += int(before!=(s.canonical(),state.model_dump_json(),plan.model_dump_json(),repr(events)))
        counts["leakage"] += int(r.scenario_id!=state.scenario_id or r.fingerprint!=s.fingerprint
                                 or r.snapshot_fingerprint!=state.snapshot_fingerprint)
        scenarios.add(s.fingerprint)
        candidates.add(r.candidate_fingerprint)
        snapshot = "initial" if state.state_version==1 else "intermediate"
        counts[snapshot]+=1
        snapshots[snapshot+"_"+r.verdict]+=1
        counts["active"]+=int(any(x.occupants for x in state.resources))
        counts["held"]+=int(any(p.holding_since is not None for p in state.positions))
        counts["terminal"]+=int(any(p.lifecycle=="COMPLETED" for p in state.positions))
        counts["active_disruption"]+=int(bool(state.active_disruptions))
        counts["future_disruption"]+=int(any(d.start>state.simulation_time for d in s.disruptions))
        counts["crossing_horizon"]+=int(any(u.start<horizon<u.end for c in plan.trains for u in c.occupations))
        counts["modelled_junction"]+=int(bool(policy.junctions))
        counts["trains"]+=len(s.trains)
        counts["occupations"]+=sum(len(c.occupations) for c in plan.trains)
        types[r.verdict]+=1
        if label:
            counts["labelled_mismatches"]+=int(label!=r.verdict)
            counts["false_valid"]+=int(label!="VALID" and r.verdict=="VALID")
        else:
            families[s.config.family]+=1
            generated_types[r.verdict]+=1
        hard.update(i.category for i in r.violations if i.classification=="hard")
        missing.update(i.category for i in r.violations if i.classification=="missing")
        counts["completed"]+=1
    for i in range(1000):
        counts["attempted"]+=1
        try:
            assess(generated(i))
        except Exception as exc:
            errors.append([i,repr(exc)])
    for i in range(3):
        for name,args,label,_ in examples(i):
            counts["attempted"]+=1
            try:
                assess(args,label)
            except Exception as exc:
                errors.append([name,repr(exc)])
    counts["failures"]=len(errors)
    return dict(**counts,unique_scenarios=len(scenarios),unique_candidates=len(candidates),by_snapshot=snapshots,
                verdicts=types,generated=generated_types,families=families,violations=hard,missing=missing,
                errors=errors,latency=stats(times),seconds=perf_counter()-start)


if __name__=="__main__":
    data = run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in data.items() if k!="errors"},data["errors"][:2])
    if any(data[k] for k in ("labelled_mismatches","false_valid","failures","determinism","mutations","leakage")):
        raise SystemExit(1)
