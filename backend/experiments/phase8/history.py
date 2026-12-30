"""Recreate historical generator inputs without reading any operator data."""
from .runner import ROOT, axes, save, digest
from .core import derive, generate_scenario, Configuration, get_args, Family


def history():
    groups = {}
    for key, start, count in [("legacy",0,1000),("baseline",10000,204),("development",20000,60),
                              ("tuning",24000,60)]:
        rows = []
        for i in range(count):
            d = derive(generate_scenario(Configuration(seed=start+i,family=get_args(Family)[i%6])))
            rows.append(digest(axes(d.scenario)))
        groups[key] = rows
    return groups


if __name__=="__main__":
    save(ROOT/"prior_semantics.json", history())
