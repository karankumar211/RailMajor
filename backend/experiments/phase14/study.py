"""Matched synthetic scenarios. No operator storage."""
from pathlib import Path
import json,sys
from hashlib import sha256
from experiments.phase11.teacher import inputs,save,axes,digest
from maintenance.windows import Request,Program
from maintenance.planner import plan_windows,METHODS
from experiments.optimization_exact import simple
ROOT=Path(__file__).parent
SEEDS=range(26100,26124)
A="BLK_GZB_ALJN_DN"
B="BLK_ALJN_HRS_DN"

def program(seed):
    n=seed-26100
    items=[Request(id="renew",resource=A,earliest=1200,latest=18000,
        duration=1800+600*((n//6)%2),priority=3)]
    if (n//6+n%6)%2:
        items.append(Request(id="inspect",resource=B,earliest=2400,latest=21000,duration=1500,priority=2))
    return Program(requests=items)

def audit():
    old=set()
    for phase,name in [(10,"scenario_manifest"),(11,"scenario_manifest"),(12,"partitions"),(13,"manifest")]:
        data=json.loads((ROOT.parent/f"phase{phase}"/(name+".json")).read_bytes())
        if phase==13:data=data["cases"]
        old.update(r["operational"] for r in data)
    for seed in [25002,*range(32940,32946),*range(34002,34014),*range(35400,35460),26004,26006,26007,26009]:
        old.add(digest(axes(inputs(seed)[0])))
    cases=[]
    for seed in SEEDS:
        s=inputs(seed)[0]
        fp=digest(axes(s))
        if fp in old or not 25139<seed<30000:raise ValueError("collision")
        old.add(fp)
        cases.append(dict(seed=seed,scenario=s.fingerprint,operational=fp,family=s.config.family,
                          program=program(seed).model_dump(mode="json")))
    spec=dict(cases=cases,methods=METHODS,horizon=86400,seconds=2,placement_seconds=.5,
              deterministic=.01,worker=1,seed=42,source={k:sha256(Path("maintenance",k).read_bytes()).hexdigest()
              for k in ("planner.py","windows.py")})
    path=ROOT/"manifest.json"
    if path.exists() and json.loads(path.read_bytes())!=json.loads(json.dumps(spec)):raise ValueError("changed protocol")
    save(path,spec)
    print(len(cases),"fresh cases")

def run(args,requests,path):
    r=plan_windows(args,requests)
    for o in r["options"]:o["plan"]=o["plan"].model_dump(mode="json")
    print(path.stem,r["status"],r["distinct"],round(r["seconds"],2),
          {k:x.get("option",{}).get("weighted",x["placement"]) for k,x in r["search"].items()})
    save(path,dict(classes={t.id:t.train_class for t in args[0].trains},result=r))

def challenges():
    args=inputs(26009)
    fixed=Request(id="blocked",resource=A,earliest=1800,latest=5400,duration=600,priority=1)
    run(args,Program(requests=[fixed]),ROOT/"existing_conflict.json")
    r=fixed.model_copy(update=dict(duration=2400))
    run(inputs(26004),Program(requests=[r,r.model_copy(update=dict(id="second"))]),ROOT/"work_conflict.json")
    reduced=Request(id="platform",resource="PB",earliest=0,latest=120,duration=15,
                    priority=2,mode="reduced",capacity=1)
    run(simple(n=3,capacity=3,spacing=20),Program(requests=[reduced]),ROOT/"reduced.json")

if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="audit":audit()
    elif mode=="pilot":run(inputs(26004),program(26106),ROOT/"pilot.json")
    elif mode=="challenges":challenges()
    else:
        for case in json.loads((ROOT/"manifest.json").read_bytes())["cases"][int(mode)::2]:
            f=ROOT/"cases"/f"{case['seed']}.json"
            if f.exists():continue
            args=inputs(case["seed"])
            assert args[0].fingerprint==case["scenario"]
            run(args,Program.model_validate(case["program"]),f)
