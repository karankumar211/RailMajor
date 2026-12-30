from .common import *
from importlib.metadata import version
from hashlib import sha256

if __name__=="__main__":
    spec=json.loads((ROOT/"protocol.json").read_bytes())
    assert {k:list(v) for k,v in SPLITS.items()}==spec["splits"]
    old=set()
    for phase in (10,11):
        old.update(r["operational"] for r in json.loads((ROOT.parent/f"phase{phase}/scenario_manifest.json").read_bytes()))
    for seed in [*range(34002,34014),*range(35400,35460),*range(32940,32946)]:
        old.add(digest(axes(inputs(seed)[0])))
    rows=[]
    for part in SPLITS:
        for seed in seeds(part):
            s=factory(seed,{})[0][0]
            h=digest(axes(s))
            if h in old or seed>=50000 or seed<36000: raise ValueError((part,seed))
            old.add(h)
            rows.append(dict(part=part,seed=seed,operational=h,fingerprint=s.fingerprint,family=s.config.family))
    save(ROOT/"partitions.json",rows)
    save(ROOT/"dependencies.json",{k:version(k) for k in ("torch","gymnasium","stable-baselines3","sb3-contrib","simpy","ortools","numpy","matplotlib")})
    print(len(rows),"distinct, no historical overlap")
