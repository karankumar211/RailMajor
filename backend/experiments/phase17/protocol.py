"""Partition audit. Operational identity excludes scenario IDs and seed."""
from .study import *
from experiments.phase8.core import scenario
from collections import Counter


def previous():
    old={}
    for n,k in [(8,'scenario_manifest'),(9,'scenario_manifest'),(10,'scenario_manifest'),
                (11,'scenario_manifest'),(12,'partitions'),(13,'manifest'),(14,'manifest')]:
        data=read(ROOT.parent/f'phase{n}'/(k+'.json'))
        for r in data['cases'] if n>=13 else data:
            fp=digest(r['axes']) if n==8 else r['signature'] if n==9 else r['operational']
            old[f"{n}-{r['seed']}-{r.get('group','')}"]=dict(seed=r['seed'],operational=fp)
    additional=[*range(1000),*range(10000,10204),*range(20000,20060),*range(24000,24060),
                *range(32940,32946),*range(34002,34014),*range(35400,35460),
                *range(27000,27007),25002,26004,26006,26007,26009,*DEV]
    for k in additional:
        old['extra-'+str(k)]=dict(seed=k,operational=digest(axes(scenario(k).scenario)))
    immutable(ROOT/'historical.json',old)
    print(len(old),'historical instances')


def audit():
    freeze()
    previous_rows=read(ROOT/'historical.json').values()
    seeds={r['seed'] for r in previous_rows}
    used={r['operational'] for r in previous_rows}
    cases=[]
    collisions=[]
    for k in SEEDS:
        s,st,h,p=inputs(k)
        fp=digest(axes(s))
        if k in seeds or fp in used:collisions.append(k)
        used.add(fp)
        cases.append(dict(seed=k,family=s.config.family,scenario=s.fingerprint,snapshot=st.snapshot_fingerprint,
            policy=digest(p.model_dump()),trains=len(s.trains),horizon=s.config.horizon,operational=fp))
    assert set(Counter(c['family'] for c in cases).values())=={100}
    assert all(c['trains']==20 and c['horizon']==86400 for c in cases)
    immutable(ROOT/'manifest.json',dict(cases=cases,prior=len(previous_rows),collisions=collisions,
        freeze=sha((ROOT/'freeze.json').read_bytes()),audit=sha(Path(__file__).read_bytes()),
        prior_hash=sha((ROOT/'historical.json').read_bytes())))
    print('Collisions',collisions)
    if collisions:raise ValueError('Partition overlap')

if __name__=='__main__':
    (previous if sys.argv[1]=='previous' else audit)()
