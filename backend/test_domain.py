import os
import random
import subprocess
import sys
from typing import get_args

import pytest
from pydantic import ValidationError
from app.data.synthetic_generator import generate_scenario
from app.domain.dispatch_plan import DispatchPlan, ValidationResult
from app.domain.scenario import Configuration, Scenario, Family


def generate(family="normal", seed=42):
    return generate_scenario(Configuration(seed=seed, family=family))


@pytest.mark.parametrize("family", get_args(Family))
def test_repeat(family):
    before = random.getstate()
    a = generate(family)
    assert a.fingerprint == generate(family).fingerprint
    assert a.fingerprint != generate(family, 43).fingerprint
    assert a.trains != generate(family, 43).trains
    assert random.getstate() == before
    assert Scenario.model_validate_json(a.canonical()) == a


def test_process_and_clock_independence():
    code = """
import datetime, sys
class Clock(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(int(sys.argv[1]), 8, 3, tzinfo=tz)
    utcnow = now
datetime.datetime = Clock
from app.data.synthetic_generator import generate_scenario, Configuration
sys.stdout.buffer.write(generate_scenario(Configuration()).canonical())
"""
    for year in ("2001", "2099"):
        output = subprocess.check_output([sys.executable, "-c", code, year],
                                         env=dict(os.environ, PYTHONHASHSEED=year))
        assert output == generate().canonical()


def test_canonical_order():
    a = generate()
    reversed_keys = dict(reversed(list(a.model_dump().items())))
    assert Scenario.model_validate(reversed_keys).canonical() == a.canonical()


def test_shared_track():
    s = generate("opposing")
    a, b = s.arcs[:2]
    assert a.block == b.block and a.direction != b.direction
    assert next(r for r in s.resources if r.id == a.block).capacity == 1
    assert s.trains[0].release == s.trains[1].release
    assert s.trains[0].route == (a.id,) and s.trains[1].route == (b.id,)


def test_independent_and_parallel():
    s = generate()
    a, b = s.arcs[:2]
    assert a.block != b.block
    data = s.model_dump(mode="json")
    data["arcs"].append(dict(data["arcs"][0], id="parallel"))
    graph = Scenario.model_validate(data).graph()
    assert set(graph[a.source][a.target]) == {a.id, "parallel"}


@pytest.mark.parametrize("path,value", [
    (("resources", 0, "capacity"), 0), (("resources", 0, "headway"), -1),
    (("arcs", 0, "block"), "unknown"), (("trains", 0, "route", 0), "ARC_GZB_ALJN"),
    (("trains", 0, "stops", 0, "platform"), "bad"),
    (("trains", 0, "stops", 1, "departure"), 0),
    (("trains", 0, "release"), -1), (("trains", 0, "release"), 1.25),
    (("disruptions", 1, "target"), "bad"), (("disruptions", 1, "end"), 900),
    (("disruptions", 3, "speed_kmh"), 0), (("disruptions", 3, "speed_kmh"), None),
    (("disruptions", 4, "runtime_percent"), 0), (("disruptions", 5, "capacity"), 1),
    (("schema_version",), "unsupported"), (("generator_version",), "unknown"),
    (("trains", 1, "id"), "TR_12423"), (("groups", 0, "junction"), "bad"),
])
def test_bad_input(path, value):
    data = generate("compound").model_dump(mode="json")
    target = data
    for name in path[:-1]:
        target = target[name]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        Scenario.model_validate(data)


def test_maintenance_interval():
    data = generate("maintenance").model_dump(mode="json")
    event = data["disruptions"][0]
    assert event["kind"] == "maintenance" and event["start"] < event["end"]
    event["end"] = event["start"]
    with pytest.raises(ValidationError):
        Scenario.model_validate(data)


def test_plan_cannot_self_validate():
    key = dict(scenario_id="x", fingerprint=generate().fingerprint, state_version=0)
    plan = dict(**key, horizon=60, algorithm="fixture", generation_status="PENDING", trains=())
    assert DispatchPlan(**plan).validation_status == "NOT_VALIDATED"
    with pytest.raises(ValidationError):
        DispatchPlan(**plan, validation_status="VALIDATED")
    with pytest.raises(ValidationError):
        ValidationResult(**key, valid=False, violations=())
