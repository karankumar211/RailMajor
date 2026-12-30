"""Run from backend with python -m experiments.phase8.runner."""
import argparse
import ctypes
import traceback
import tracemalloc
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from statistics import mean
from experiments.optimization_exact import simple
from experiments.optimization_verify import context
from .core import (ROOT, clock, sha, encode, save, json, case, semantic_axes, trial, portfolio,
                   digest, dispatch, POLICIES, Path, Counter, os)

PARTITIONS = dict(historical=[0,9999], baseline=[10000,10203], development=[20000,20059],
                  tuning=[24000,24059], formal=[30000,30599], robustness=[31020,31079],
                  simulation=[32000,32999], learning_train=[33000,44999],
                  learning_validation=[45000,49999], final=[90000,90599])
SCALE = [(n, spacing, headway) for n in (10,20,50,100,200)
         for spacing in (40,0) for headway in (1,2,3)]
SUB = list(range(30000,30060))
FROZEN = dict(reference="rail-cpsat-1", primary="rail-cpsat-2", seconds=2, det=.005, workers=1,
              seed=42, probe=.25, thresholds=[3600,14400], subset=SUB, repeats=SUB[:30],
              budgets=[.5,1,2,5,10], scale=SCALE, bootstrap=[42,4000], rolling=28800,
              hypotheses=["BEST beats EDD", "BEST beats STATIC", "BEST beats portfolio",
                          "BEST raises availability vs cold", "v2 raises certified floor vs v1 native",
                          "10s beats 0.5s on objective"],
              test="one-sided exact paired sign, Holm 6 at .05, ties excluded")
IDS = list(range(30000,30600))+list(range(31020,31080))+list(range(30))


def load(path):
    return json.loads(path.read_bytes())


def source():
    paths = [ROOT/f"{k}.py" for k in ("core","model","runner")]
    paths += list(Path("app").rglob("*.py")) + list(ROOT.parent.glob("*.py"))
    return sha(b"".join(p.read_bytes() for p in sorted(paths)))


def freeze():
    pilot = load(ROOT/"development_tuning.json")
    assert len(pilot)==8 and all(r["match"] for r in load(ROOT/"model_equivalence.json"))
    estimate = mean(sum(r["system_seconds"] for r in x["trials"][:3]) -
                    2*sum(v["seconds"] for v in x["base"].values()) for x in pilot)
    manifest = dict(environment=context(), code=source(), partitions=digest(PARTITIONS),
                    configuration=digest(FROZEN), jobs=IDS, pilot_primary_seconds=estimate,
                    estimated_serial_seconds=estimate*800+60*18.5+30*.5,
                    historical={p.name:sha(p.read_bytes()) for p in ROOT.parent.glob("*.json")})
    manifest["id"] = sha(encode(manifest))
    for file, data in [("seed_partitions", PARTITIONS), ("frozen_configuration", FROZEN),
                       ("experiment_manifest", manifest)]:
        path = ROOT/(file+".json")
        if path.exists() and path.read_bytes()!=encode(data):
            raise ValueError("refusing to overwrite "+file)
        save(path,data)
    print(manifest["id"],manifest["estimated_serial_seconds"])


def verify():
    m = load(ROOT/"experiment_manifest.json")
    uid = m.pop("id")
    if (sha(encode(m))!=uid or source()!=m["code"] or digest(FROZEN)!=m["configuration"]
        or digest(PARTITIONS)!=m["partitions"] or m["environment"]!=context()
        or any((ROOT/(name+".json")).read_bytes()!=encode(value) for name,value in
               [("seed_partitions",PARTITIONS),("frozen_configuration",FROZEN)])):
        raise ValueError("frozen inputs changed")
    return uid


def axes(s):
    a = semantic_axes(s)
    times = sorted(a["releases"])
    a.update(routes=[t.route for t in s.trains], classes=[t.train_class for t in s.trains],
             directions=[t.direction for t in s.trains], capacity=[r.capacity for r in s.resources],
             spacing=[b-x for x,b in zip(times,times[1:])], density=sum(t<1800 for t in times),
             duration=[d.end-d.start for d in s.disruptions],
             intensity=[(d.kind,d.capacity,d.speed_kmh,d.runtime_percent) for d in s.disruptions],
             maintenance=[(d.start,d.end) for d in s.disruptions if d.kind=="maintenance"])
    return {k:digest(v) for k,v in a.items()}


def rolling(a):
    start = clock()
    horizon = 28800
    results = {}
    for name in POLICIES:
        d = dispatch(*a,horizon,name)
        v = d["report"]
        results[name] = dict(diagnostics=d["diagnostics"],status=d["status"], verdict=v.verdict if v else "NONE")
        if v:
            results[name].update(completed=v.metrics.completed,deferred=v.metrics.deferred,
                unfinished=v.metrics.unfinished, active=sum(t.status in ("HELD","IN_PROGRESS") for t in d["plan"].trains),
                boundaries=[t.boundary.model_dump() for t in d["plan"].trains if t.boundary],
                coverage=[c.model_dump() for c in v.coverage], record=v.validation_id,
                candidate=v.candidate_fingerprint, delay=v.metrics.weighted_delay)
    best = min((k for k,r in results.items() if r["verdict"]=="VALID"),
               key=lambda k:(-results[k]["completed"],results[k]["delay"] or 0,k), default=None)
    return dict(mode="UNSUPPORTED_MODE",results=results,best=best,seconds=clock()-start,horizon=horizon)


def peak():
    if os.name=="nt":
        counters = (ctypes.c_size_t*12)()
        size = ctypes.sizeof(counters)
        counters[0] = size
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),
                                                    ctypes.byref(counters),size):
            return counters[1]


def scale_hint(a, n, spacing, gap):
    from experiments.validation_cases import fixture
    from .core import assess, validate, H
    start = clock()
    s, st, events, policy = a
    template = fixture(n=n, spacing=max(spacing,10+gap),headway=gap)[2]
    plan = template.model_copy(update=dict(fingerprint=s.fingerprint, snapshot_fingerprint=st.snapshot_fingerprint,
                                           policy_fingerprint=digest(policy.model_dump())))
    row = assess(a,plan,validate(s,st,plan,policy,events,H))
    row["seconds"] = clock()-start
    if row["cost"] is None:
        raise ValueError(str(row)[:450])
    return {"ORDER":row},{"ORDER":plan},"ORDER"


def job(i):
    start = clock()
    scale = i<30
    a = simple(n=SCALE[i][0],spacing=SCALE[i][1],headway=SCALE[i][2]) if scale else case(i,i>=31020)
    s, st, events, p = a
    prep = clock()-start
    meta = dict(seed=i, family=s.config.family, scenario=s.fingerprint,snapshot=st.snapshot_fingerprint,
                policy=digest(p.model_dump()), config=s.config.model_dump(),events=[e.model_dump() for e in events],
                axes=axes(s), states=dict(Counter(x.lifecycle for x in st.positions)),time=st.simulation_time)
    b = scale_hint(a,*SCALE[i]) if scale else portfolio(a)
    def run(*args,**kwargs):
        r = trial(a,b,*args,**kwargs)
        for k in ("raw_seconds","system_seconds"):
            r[k]+=prep
        return r
    if scale:
        tracemalloc.start()
        cold = run(warm="COLD")
        python = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        warm = run()
        return dict(workload=SCALE[i],cold=cold,warm=warm,base=b[0],meta=meta,
                    process_peak=peak(),python_peak=python,prep=prep)
    out = dict(meta=meta,base=b[0],best=b[2],prep=prep,primary=run())
    if i<31020:
        out.update(reference=run(1),cold=run(warm="COLD"))
    if i in SUB:
        out.update(edd=run(warm="EDD"),static=run(warm="STATIC"),rolling=rolling(a),
                   budgets=[run(seconds=x,det=20) for x in FROZEN["budgets"]])
        if i in FROZEN["repeats"]:
            a2 = case(i)
            b2 = portfolio(a2)
            out.update(repeat=trial(a2,b2),wall_repeat=trial(a2,b2,seconds=.5,det=20),
                       context2=[a2[0].fingerprint,a2[1].snapshot_fingerprint,digest(a2[3].model_dump())])
    return out


def checkpoint(path, uid, i):
    record = load(path)
    if (record["id"]!=uid or record["index"]!=i or record["checksum"]!=sha(encode(record["data"]))):
        raise ValueError(str(path))
    return record["data"]


def execute(uid, i, folder):
    path = folder/f"{i}.json"
    start = clock()
    try:
        data = job(i)
    except Exception:
        data = dict(error=traceback.format_exc())
    data["elapsed"] = clock()-start
    save(path,dict(id=uid,index=i,data=data,checksum=sha(encode(data))))
    return i, data.get("error","")


def main(folder, workers, retry):
    uid = verify()
    todo = []
    for i in IDS:
        path = folder/f"{i}.json"
        if not path.exists():
            todo.append(i)
        elif "error" in checkpoint(path,uid,i) and retry:
            os.replace(path,path.with_suffix(f".failed-{clock()}.json"))
            todo.append(i)
    print("pending",len(todo))
    start = clock()
    done = 0
    # Interleave long jobs with the primary cohort.
    todo.sort(key=lambda i: (i%60, i))
    with ProcessPoolExecutor(workers) as pool:
        active = set()
        while active or todo:
            while todo and len(active)<workers:
                active.add(pool.submit(execute,uid,todo.pop(0),folder))
            finished, active = wait(active,return_when=FIRST_COMPLETED)
            for f in finished:
                i,error = f.result()
                done += 1
                if error or done%10==0 or not active:
                    print(done,i,"ETA seconds",round((clock()-start)*(len(todo)+len(active))/done),error,flush=True)
                if error:
                    raise RuntimeError("inspect checkpoint and retry explicitly")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze",action="store_true")
    parser.add_argument("--workers",type=int,choices=range(1,7),default=2)
    parser.add_argument("--retry",action="store_true")
    parser.add_argument("--folder",type=Path,default=ROOT/"checkpoints")
    args = parser.parse_args()
    if args.freeze:
        freeze()
    else:
        main(args.folder,args.workers,args.retry)
