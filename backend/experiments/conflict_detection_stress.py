"""Unlabelled multi-train checks plus a separate hand-labelled interval oracle."""
from collections import Counter
from pathlib import Path
from time import perf_counter
from typing import get_args
import json
import platform

from app.data.synthetic_generator import Configuration, generate_scenario
from app.domain.conflicts import Use
from app.domain.disruptions import Disruption
from app.domain.events import Event
from app.domain.infrastructure import Resource
from app.domain.scenario import Family
from app.services.conflicts.detector import detect, scan
from app.services.conflicts.graph import graph, serialize
from app.services.twin.reducer import reduce_event
from .digital_twin_stress import stats


def resource(kind="block", capacity=1, headway=0, name="R"):
    return Resource(id=name, kind=kind, capacity=capacity, headway=headway,
                    station=None if kind=="block" else "X", directions=("DOWN",),
                    length_m=100, speed_kmh=60)


def use(train, start, end, r="R", kind="block", direction="DOWN", **kw):
    return Use(train=train, start=start, end=end, resource=r, kind=kind, direction=direction, **kw)


def labelled():
    expected = missed = extra = 0
    details = []
    for name, r, intervals, effects, truth in [
        ("disjoint", resource(), [(0,3),(5,8)], [], []),
        ("touch", resource(), [(1,5),(5,7)], [], []),
        ("equal", resource(), [(1,9),(1,9)], [], [("SAME_DIRECTION_OCCUPANCY",1,9,"AB")]),
        ("contained", resource(), [(1,9),(3,6)], [], [("SAME_DIRECTION_OCCUPANCY",3,6,"AB")]),
        ("threshold", resource(headway=4), [(1,5),(9,12)], [], []),
        ("clearance", resource(headway=4), [(1,5),(8,12)], [], [("HEADWAY",8,9,"AB")]),
        ("two tracks", resource("platform",2), [(1,8),(3,5)], [], []),
        ("three on two", resource("loop",2), [(1,9),(3,6),(5,10)], [], [("LOOP_CAPACITY",5,6,"ABC")]),
        ("handover", resource("platform",2), [(1,5),(1,6),(5,9)], [], []),
        ("closure", resource(), [(1,9)], [Disruption(id="D",target="R",kind="track_closure",start=3,end=6)],
         [("TRACK_CLOSURE",3,6,"A")]),
    ]:
        rows = [use(chr(65+i), a,b,kind=r.kind) for i,(a,b) in enumerate(intervals)]
        findings,_ = scan([r],rows,effects,0,20)
        actual = [(f.kind,f.start,f.end,"".join(sorted(u.train for u in f.evidence))) for f in findings]
        expected += len(truth)
        missed += sum((Counter(truth)-Counter(actual)).values())
        extra += sum((Counter(actual)-Counter(truth)).values())
        details.append(dict(name=name, expected=truth, actual=actual))
    return dict(fixtures=details, expected=expected, detected=expected-missed, missed=missed, unexpected=extra)


def run():
    start = perf_counter()
    families = get_args(Family)
    times, reference = [], []
    distribution, kinds, sources, gaps = Counter(), Counter(), Counter(), Counter()
    counts = Counter(dict(attempted=0,evaluated=0,trains=0,intervals=0,conflicts=0,
                          differential_mismatches=0,graph_losses=0,determinism_mismatches=0,
                          leakage=0,mutations=0,unexpected_failures=0))
    errors = []
    for i in range(1000):
        family = families[i % len(families)]
        distribution[family] += 1
        counts["attempted"] += 1
        try:
            s = generate_scenario(Configuration(seed=i,family=family))
            key = f"case-{i}"
            state = reduce_event(s,None,Event(scenario_id=key,event_id="initial",kind="initialize",
                                               expected_version=0,time=0))
            original = state.model_dump_json()
            t = perf_counter()
            result = detect(s,state,s.config.horizon)
            times.append((perf_counter()-t)*1000)
            t = perf_counter()
            other = detect(s,state,s.config.horizon,exhaustive=True)
            reference.append((perf_counter()-t)*1000)
            counts["differential_mismatches"] += int(result.conflicts != other.conflicts)
            again = detect(s,state,s.config.horizon)
            counts["determinism_mismatches"] += int(result != again or serialize(result)!=serialize(again))
            assert {u.train for u in result.intervals} == {t.id for t in s.trains}
            assert sum(u.kind=="block" for u in result.intervals)==sum(len(t.route) for t in s.trains)
            g = graph(result)
            ids = {c.conflict_id for c in result.conflicts}
            actual = {d["conflict_id"] for _,_,d in g.edges(data=True)}
            def preserved(c):
                participants = c.train_ids
                pairs = [participants] if len(participants) == 2 else [
                    (train, "conflict:" + c.conflict_id) for train in participants]
                for a, b in pairs:
                    edge = g.get_edge_data(a, b, c.conflict_id)
                    if not edge or any(edge[k] != getattr(c, k) for k in (
                            "occurrence", "kind", "resource", "start", "end", "source", "severity", "state_version")):
                        return False
                return True
            counts["graph_losses"] += int(len(ids)!=len(result.conflicts) or ids!=actual or
                                           not set(result.train_ids).issubset(g) or
                                           not all(map(preserved, result.conflicts)))
            counts["leakage"] += int(result.scenario_id!=key or any(c.scenario_id!=key for c in result.conflicts))
            counts["mutations"] += int(original != state.model_dump_json())
            counts["trains"] += len(result.train_ids)
            counts["intervals"] += len(result.intervals)
            counts["conflicts"] += len(result.conflicts)
            kinds.update(c.kind for c in result.conflicts)
            sources.update(c.source for c in result.conflicts)
            gaps.update(g.code for g in result.coverage)
            counts["evaluated"] += 1
        except Exception as exc:
            errors.append([i,repr(exc)])
            counts["unexpected_failures"] += 1
    return dict(python=platform.python_version(),seed_range=[0,999],family_order=families,
                distribution=distribution,**counts,by_type=kinds,by_source=sources,coverage=gaps,
                labelled=labelled(),optimized_ms=stats(times),reference_ms=stats(reference),
                errors=errors,seconds=perf_counter()-start)


if __name__ == "__main__":
    result = run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in result.items() if k not in ("errors","labelled")})
    print(result["errors"][:3])
    if any(result[k] for k in ("differential_mismatches","graph_losses","determinism_mismatches",
                               "leakage","mutations","unexpected_failures")) or any(
            result["labelled"][k] for k in ("missed","unexpected")):
        raise SystemExit(1)
