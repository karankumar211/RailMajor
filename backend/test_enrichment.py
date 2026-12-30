from typing import get_args
import pytest
from app.domain.scenario import Configuration, Family
from app.services.enrichment import generate_scenario, derive, gaps, trusted, movement_id
from app.services.validation.validator import validate
from experiments.validation_stress import generated


@pytest.mark.parametrize("family",get_args(Family))
def test_enriched(family):
    s=generate_scenario(Configuration(family=family))
    old=s.canonical()
    d=derive(s)
    assert s.canonical()==old and d==derive(s) and d.scenario.fingerprint!=s.fingerprint
    assert gaps(s,trusted(s,"standard"))["length"]==20
    assert not any(gaps(d.scenario,trusted(d.scenario,"research-1")).values())
    for j in d.policy.junctions:
        assert len({movement_id(j.resource,m) for m in j.movements})==len(j.movements)
        assert all((x,y) in j.incompatible for x in j.movements for y in j.movements)
    with pytest.raises(ValueError):
        trusted(s,"research-1")


def test_registry():
    args=generated(0)
    assert validate(*args).verdict!="VALID"
    assert trusted(args[0],"fixture",tests={"fixture":args[3]})==args[3]
    with pytest.raises(ValueError):
        trusted(args[0],"weak")
