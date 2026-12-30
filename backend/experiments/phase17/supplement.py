"""Check exact early family offsets as well as the wider development grid."""
from .study import ROOT,read,immutable,digest,axes
from experiments.phase8.core import Configuration,generate_scenario,get_args,Family,derive

manifest=read(ROOT/'manifest.json')
used={r['operational'] for r in manifest['cases']}
reserved={r['seed'] for r in manifest['cases']}
rows=[]
for offset,n in [(0,1000),(10000,204),(20000,60)]:
    for i in range(n):
        seed=offset+i
        family=get_args(Family)[i%6]
        s=generate_scenario(Configuration(seed=seed,family=family))
        if offset:s=derive(s).scenario
        rows.append(dict(seed=seed,family=family,operational=digest(axes(s))))
collisions=[r for r in rows if r['operational'] in used or r['seed'] in reserved]
immutable(ROOT/'early_families.json',dict(rows=rows,collisions=collisions))
print(len(rows),len(collisions))
assert not collisions

