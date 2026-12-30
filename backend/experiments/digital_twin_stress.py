"""Synthetic reducer verification. No simulation scheduler, HTTP or SQL in timed loop."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import get_args

from app.data.synthetic_generator import Configuration, generate_scenario
from app.domain.events import Event, TransitionError
from app.domain.scenario import Family
from app.domain.state import Snapshot
from app.services.twin.reducer import reduce_event, replay


def semantic_axes(s):
    # Replace identifiers with stable structural ordinals within a family.
    names = {x.id: i for i, x in enumerate((*s.trains, *s.resources))}
    return {
        "releases": [t.release for t in s.trains],
        "timetable": [[(p.arrival, p.departure) for p in t.stops] for t in s.trains],
        "initial_delays": [t.initial_delay for t in s.trains],
        "parameters": [d.model_dump(exclude={"target", "id"}) for d in s.disruptions],
        "locations": [names[d.target] for d in s.disruptions],
        "resources": [r.model_dump(exclude={"id", "station"}) for r in s.resources],
    }


def sequence(s, key):
    train = s.trains[0]
    ready = train.release + train.initial_delay
    platform = train.stops[0].platform
    block = next(a.block for a in s.arcs if a.id == train.route[0])
    arrival = ready + train.stops[1].arrival - train.stops[0].departure + 1
    # The compound case closes the first arrival platform until t=3600.
    # Retain block occupancy through the last unavailable second.
    for d in s.disruptions:
        if d.target == train.stops[1].platform and d.start <= arrival < d.end and d.capacity == 0:
            arrival = d.end
    steps = [(0, "initialize", None), (ready, "release", platform), (ready, "hold_start", platform),
             (ready + 1, "hold_end", platform), (ready + 1, "enter", block), (arrival, "exit", block)]
    if len(train.route) == 1:
        steps.append((arrival + s.config.dwell, "complete", train.stops[1].platform))
    for time in sorted({0, s.config.horizon, *(v for d in s.disruptions for v in (d.start, d.end))}):
        steps.append((time, "advance", None))
    for i, (time, kind, resource) in enumerate(sorted(steps, key=lambda item: item[0])):
        yield Event(scenario_id=key, event_id=f"e{i}", expected_version=i, time=time, kind=kind,
                    payload=dict(train_id=train.id, resource_id=resource) if resource else None)


def stats(values):
    ordered = sorted(values)
    if not ordered:
        return {}
    return dict(samples=len(values), mean_ms=mean(values), **{
        f"p{n}_ms": ordered[(len(values)*n-1)//100] for n in (50, 95, 99)})


def run(count=1000):
    start = perf_counter()
    families = get_args(Family)
    diversity = defaultdict(lambda: defaultdict(set))
    distribution = Counter()
    counts = dict(attempted=0, initialized=0, completed_checks=0, events_attempted=0, accepted=0,
                  expected_rejections=0, unexpected_failures=0, version_errors=0, occupancy_errors=0,
                  replay_mismatches=0, fingerprint_mismatches=0, leakage=0)
    latencies, reads, errors = [], [], []
    for seed in range(count):
        family = families[seed % len(families)]
        distribution[family] += 1
        counts["attempted"] += 1
        key = f"run-{seed}"
        try:
            s = generate_scenario(Configuration(seed=seed, family=family))
            axes = semantic_axes(s)
            for axis, value in {**axes, "combined": axes}.items():
                diversity[family][axis].add(hashlib.sha256(json.dumps(value, sort_keys=True).encode()).digest())
            events = list(sequence(s, key))
            state = None
            for i, event in enumerate(events, 1):
                counts["events_attempted"] += 1
                t = perf_counter()
                state = reduce_event(s, state, event)
                latencies.append(1000 * (perf_counter()-t))
                counts["accepted"] += 1
                counts["initialized"] += int(i == 1)
                counts["version_errors"] += int(state.state_version != i or state.simulation_time != event.time)
                counts["leakage"] += int(state.scenario_id != key)
                actual = sorted((o.train_id, r.resource_id) for r in state.resources for o in r.occupants)
                expected = sorted((p.train_id, p.resource_id) for p in state.positions if p.resource_id)
                if actual != expected or any(r.count != len(r.occupants) for r in state.resources):
                    counts["occupancy_errors"] += 1
                assert state.active_disruptions == tuple(d for d in s.disruptions if d.start <= event.time < d.end)
            raw = state.model_dump_json()
            t = perf_counter()
            restored = Snapshot.model_validate_json(raw)
            reads.append(1000 * (perf_counter()-t))
            rebuilt = replay(s, events)
            counts["replay_mismatches"] += int(restored != rebuilt or state != restored)
            counts["fingerprint_mismatches"] += int(state.snapshot_fingerprint != rebuilt.snapshot_fingerprint)
            for expected_code, changes in (("CROSS_SCENARIO", {"scenario_id": key+"-other"}),
                                           ("INVALID_TIME", {"time": 0})):
                invalid = events[-1].model_copy(update=dict(expected_version=len(events), event_id="negative", **changes))
                counts["events_attempted"] += 1
                try:
                    reduce_event(s, state, invalid)
                except TransitionError as exc:
                    if exc.code != expected_code:
                        raise
                    counts["expected_rejections"] += 1
                else:
                    counts["leakage"] += int(expected_code == "CROSS_SCENARIO")
                    raise AssertionError("Invalid event accepted")
            counts["completed_checks"] += 1
        except Exception as exc:
            counts["unexpected_failures"] += 1
            errors.append([seed, repr(exc)])
    return dict(scope="pure reducer plus in-memory snapshot JSON decoding, no SQL or HTTP",
                seeds=[0, count-1], family_order=families, distribution=distribution, **counts,
                reducer=stats(latencies), snapshot_decode=stats(reads), seconds=perf_counter()-start,
                errors=errors, distinct_operational_values={
                    family: {axis: len(values) for axis, values in axes.items()}
                    for family, axes in diversity.items()})


if __name__ == "__main__":
    report = run()
    output = json.dumps(report, indent=2)
    Path(__file__).with_suffix(".json").write_text(output+"\n", encoding="utf8")
    print(output)
    if any(report[k] for k in ("unexpected_failures", "version_errors", "occupancy_errors",
                               "replay_mismatches", "fingerprint_mismatches", "leakage")):
        raise SystemExit(1)
