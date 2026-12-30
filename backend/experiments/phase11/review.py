"""Descriptive checks only. Does not fit, select or alter a locked label."""
from .teacher import ROOT,save,portfolio,inputs,label,build
from graph_learning.cycles import cycles
import json,gzip
def read(f):
    return json.loads(gzip.decompress(f.read_bytes()))
if __name__=="__main__":
    rows=[]
    for f in sorted((ROOT/"pilot").glob("*.gz")):
        r=read(f)
        seed=r["meta"]["seed"]
        a=inputs(seed)
        base,plans,_=portfolio(a)
        different=set()
        near=set()
        for name,plan in plans.items():
            if base[name]["verdict"]!="VALID":continue
            cost=base[name]["cost"]
            delta=(cost-r["meta"]["objective"])/r["meta"]["objective"]
            alt=label(r["graph"],a[0],plan)
            ids=[j for j,(x,y) in enumerate(zip(alt,r["labels"])) if x[0]!=y[0]]
            different.update(ids)
            if abs(delta)<=.01:near.update(ids)
        rows.append(dict(seed=seed,changed=sorted(different),near=sorted(near)))
    save(ROOT/"alternative_policy_probe.json",rows)
    print(sum(len(r["changed"]) for r in rows),sum(len(r["near"]) for r in rows))
    p=iter(read(ROOT/"test/predictions.json.gz")["probabilities"]["typed"])
    raw=[]
    for f in sorted((ROOT/"test").glob("[0-9]*.gz")):
        r=read(f)
        g=r["graph"]
        assert g==build(*inputs(r["meta"]["seed"]))
        values=[next(p) for q in g["pairs"]]
        blocked={n for c in cycles(g,values) for n in c}
        for j,(v,q,y) in enumerate(zip(values,g["pairs"],r["labels"])):
            i,k=q["key"][:2]
            why="cycle" if i in blocked or k in blocked else "uncertain" if max(v,1-v)<.6 else "model"
            raw.append([r["meta"]["seed"],j,why,int((v>.5 if why=="model" else q["votes"][2])==y[0])])
    from collections import Counter
    print(Counter(r[2] for r in raw),sum(r[3] for r in raw)/len(raw))
    save(ROOT/"fallback_review.json",raw)
