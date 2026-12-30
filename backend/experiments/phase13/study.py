"""Matched full-journey cohort. Isolated from operator storage."""
from experiments.phase11.teacher import inputs,save,axes,digest
from pathlib import Path
from hybrid.engine import recommend,VERSION
import sys,json,torch
from hashlib import sha256
torch.set_num_threads(1)
ROOT=Path(__file__).parent
FORMAL=range(25104,25140)

def audit():
    fingerprints=set()
    for k,f in ((10,"scenario_manifest"),(11,"scenario_manifest"),(12,"partitions")):
        data=json.loads((ROOT.parent/f"phase{k}"/(f+".json")).read_bytes())
        fingerprints.update(r["operational"] for r in data)
    for seed in [*range(34002,34014),*range(35400,35460),*range(32940,32946),25002]:
        fingerprints.add(digest(axes(inputs(seed)[0])))
    cases=[]
    for seed in FORMAL:
        s=inputs(seed)[0]
        fp=digest(axes(s))
        if fp in fingerprints or not 24059<seed<30000:raise ValueError("partition overlap")
        fingerprints.add(fp)
        cases.append(dict(seed=seed,family=s.config.family,operational=fp,scenario=s.fingerprint))
    spec=dict(cases=cases,version=VERSION,pilot=25002,seconds=2,deterministic=.01,workers=1,
        horizon=86400,seed=42,bootstrap=4000,controls=["EDD","STATIC"],
        objective="independently validated complete weighted delay",
        source={p.name:sha256(p.read_bytes()).hexdigest() for p in Path("hybrid").glob("*.py") if p.name!="api.py"})
    path=ROOT/"manifest.json"
    if path.exists() and json.loads(path.read_bytes())!=spec:raise ValueError("changed study")
    save(path,spec)
    print(len(cases),"disjoint fingerprints")

def run(case):
    seed=case["seed"]
    path=ROOT/"cases"/f"{seed}.json"
    if path.exists():
        if json.loads(path.read_bytes())["case"]!=case: raise ValueError("wrong case")
        return
    args=inputs(seed)
    result=recommend(args,controls=True)
    assert args[0].fingerprint==case["scenario"]
    for opt in result["options"]:
        opt["plan"]=opt["plan"].model_dump(mode="json")
    save(path,dict(case=case,classes={t.id:t.train_class for t in args[0].trains},result=result))
    print(seed,result["status"],result.get("distinct"),round(result["seconds"],3),
          [(r["source"],r["weighted"]) for r in result["options"]])

if __name__=="__main__":
    if sys.argv[1]=="audit":audit()
    else:
        for case in json.loads((ROOT/"manifest.json").read_bytes())["cases"][int(sys.argv[1])::2]:
            run(case)
