"""Immutable corridor derivatives. Never rebind a source snapshot to a derivative."""
from itertools import product
from typing import Literal
from app.data.synthetic_generator import generate_scenario, CLASSES
from app.domain.infrastructure import Contract, Positive, Seconds
from app.domain.scenario import Scenario
from app.services.validation.contracts import Crossing, ValidationPolicy, digest


class Profile(Contract):
    version: Literal["research-1"] = "research-1"
    lengths_m: tuple[Positive, Positive, Positive, Positive] = (550,500,350,700)
    duration: Positive = 20
    clearance: Seconds = 30


class Derived(Contract):
    source_fingerprint: str
    profile: Profile
    scenario: Scenario
    policy: ValidationPolicy

    @property
    def policy_fingerprint(self):
        return digest(self.policy.model_dump())


def movement_id(resource, pair):
    return digest((resource, pair))


def derive(source: Scenario, profile=Profile()):
    trains = tuple(t if t.length_m is not None else t.model_copy(update={
        "length_m":profile.lengths_m[CLASSES.index(t.train_class)]}) for t in source.trains)
    enriched = Scenario.model_validate({**source.model_dump(),"trains":trains})
    specs = []
    for r in enriched.resources:
        if r.kind!="junction":
            continue
        pairs = tuple(sorted((x.id,y.id) for x in source.arcs for y in source.arcs
                             if x.target==r.station==y.source and x.source!=y.target))
        if not pairs:
            raise ValueError("No supported through movement")
        specs.append(Crossing(resource=r.id,duration=profile.duration,clearance=profile.clearance,
                              movements=pairs,incompatible=tuple(product(pairs,repeat=2))))
    return Derived(source_fingerprint=source.fingerprint,scenario=enriched,profile=profile,
                   policy=ValidationPolicy(junctions=specs))


def trusted(scenario, name, *, tests=None):
    if name=="standard":
        return ValidationPolicy()
    if name=="research-1":
        expected = derive(generate_scenario(scenario.config))
        if expected.scenario!=scenario:
            raise ValueError("Research policy requires the matching enriched corridor")
        return expected.policy
    if tests and name in tests:
        return tests[name]
    raise ValueError("Unknown policy")


def gaps(s, policy):
    resources = {r.id:r for r in s.resources}
    specs = {j.resource:j for j in policy.junctions}
    counts = dict(length=0,compatibility=0,holding=0,headway=0,mapping=0,clearance=0)
    for t in s.trains:
        counts["length"]+=int(t.length_m is None)
        for stop in t.stops:
            choices = [resources[k] for k in t.compatible_platforms if resources[k].station==stop.station
                       and t.train_class in resources[k].compatible and t.direction in resources[k].directions
                       and (not t.length_m or resources[k].length_m>=t.length_m)]
            counts["compatibility"]+=int(not choices)
            counts["holding"]+=int(not any(r.can_hold for r in choices))
    for r in s.resources:
        counts["headway"]+=int(r.headway is None)
        if r.kind=="junction":
            spec = specs.get(r.id)
            counts["clearance"]+=int(spec is None or spec.clearance is None)
            for x in s.arcs:
                for y in s.arcs:
                    if x.target==r.station==y.source and x.source!=y.target:
                        counts["mapping"]+=int(not spec or (x.id,y.id) not in spec.movements)
    return counts
