"""Resumable bounded paired study, independent of database and HTTP."""
import argparse
import gzip
import json
import os
import traceback
import tracemalloc
from pathlib import Path
from statistics import mean
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from typing import get_args
import simpy
import pyarrow
from app.domain.disruptions import Disruption
from app.domain.scenario import Configuration,Family
from app.services.enrichment import derive,generate_scenario
from app.services.twin.reducer import replay as canonical_replay
from app.services.dispatch.policies import POLICIES
from experiments.digital_twin_stress import sequence
from experiments.optimization_exact import simple
from experiments.phase8.runner import axes,peak
from experiments.phase8.core import save,sha,encode,digest
from simulation.contracts import Settings,VERSION
from simulation.service import Episode
from simulation.replay import replay

ROOT = Path(__file__).parent
RAW = ROOT/"episodes"
STRESS = list(range(32040,32240))
MATCH = list(range(32340,32400))
SCALE = [(n,spacing,gap) for n in (10,20,50,100,200) for spacing in (40,0) for gap in (1,2,3)]
JOBS = [("stress",i) for i in STRESS]+[("cp",i) for i in MATCH]+[("scale",i) for i in range(len(SCALE))]
REPEAT = STRESS[:60]


def context(seed,intermediate=True):
    d = derive(generate_scenario(Configuration(seed=seed,family=get_args(Family)[seed%6])))
    s = d.scenario
    stage = ("initialize","release","hold_start","initialize")[(seed//6)%4] if intermediate else "initialize"
    events = []
    for e in sequence(s,f"study-{seed}"):
        events.append(e)
        if e.kind==stage:
            break
    return s,canonical_replay(s,events),tuple(events),d.policy


def shocks(seed,compound):
    first = 240+int(digest([seed,"closure"])[:6],16)%120
    a = Disruption(id="shock1",kind="track_closure",target="BLK_GZB_ALJN_DN",start=first,end=first+2400)
    b = Disruption(id="shock2",kind="maintenance",target="BLK_ALJN_HRS_DN",start=first+60,end=first+3000)
    return (a,b) if compound else (a,)


def designs(group,seed):
    if group=="scale":
        n,spacing,gap = SCALE[seed]
        yield simple(n=n,spacing=spacing,headway=gap),Settings(profile="fixture",seed=seed+900000,wall=90,attempts=200000)
        return
    a = context(seed,group=="stress")
    if group=="stress":
        for policy in POLICIES:
            yield a,Settings(seed=700000+seed,policy=policy,stochastic=True)
        return
    for stochastic in (False,True):
        for mode in ("online","fixed","replan"):
            yield a,Settings(seed=700000+seed,mode=mode,stochastic=stochastic,
                run_extra=0,release_extra=0,dwell_extra=0,period=300 if mode=="replan" and not stochastic else 0,replans=1,
                unexpected=shocks(seed,(seed//6)%2) if stochastic else ())


def one(a,cfg):
    r = Episode(*a,cfg).run()
    r["replay"] = replay(a[0],r["events"]).snapshot_fingerprint==r["final"]
    if not r["replay"]:
        raise ValueError("replay mismatch")
    return r


def run(group,seed):
    rows = []
    for a,cfg in designs(group,seed):
        if group=="scale":
            tracemalloc.start()
        r = one(a,cfg)
        if group=="scale":
            r["python_peak"] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            r["process_peak"] = peak()
        if (group=="stress" and seed in REPEAT and cfg.policy=="EDD") or (
                group=="cp" and seed==MATCH[0] and cfg.mode=="replan"):
            other = one(a,cfg)
            r["repeat"] = {k:r[k]==other[k] for k in
                ("initial","scenario","settings","events","uses","decisions","final","status","metrics","fingerprint")}
            r["repeat_id"] = other["fingerprint"]
        rows.append(r)
    return dict(group=group,seed=seed,family=a[0].config.family,rows=rows,
                signature=digest(axes(a[0])),scenario=a[0].fingerprint)


def manifest():
    files = sorted(Path("simulation").glob("*.py"))+[Path(__file__)]
    return dict(version=VERSION,simpy=simpy.__version__,pyarrow=pyarrow.__version__,
        jobs=JOBS,scale=SCALE,repeats=REPEAT,source={p.name:sha(p.read_bytes()) for p in files if p.name!="api.py"},
        uncertainty="700000 + scenario seed",policy=list(POLICIES),seed_scope=[32000,32999])


def path(group,seed):
    return RAW/f"{group}-{seed}.json.gz"


def read(group,seed,uid):
    data = json.loads(gzip.decompress(path(group,seed).read_bytes()))
    if data["uid"]!=uid or (data["group"],data["seed"])!=(group,seed):
        raise ValueError("wrong job")
    return data


def execute(job,uid):
    group,seed = job
    start = perf_counter()
    try:
        result = run(group,seed)
    except Exception:
        result = dict(group=group,seed=seed,error=traceback.format_exc())
    result.update(uid=uid,seconds=perf_counter()-start)
    save(path(*job),gzip.compress(encode(result),compresslevel=1,mtime=0),True)
    return job,result.get("error"),[r["status"] for r in result.get("rows",[])]


def study(workers,retry,pilot):
    m = manifest()
    uid = digest(m)
    file = ROOT/"experiment_manifest.json"
    if pilot:
        if file.exists() and file.read_bytes()!=encode(m):
            raise ValueError("frozen configuration differs")
        jobs = [("stress",32040),("cp",32340),("scale",0)]
        timings = []
        for job in jobs:
            start = perf_counter()
            data = run(*job)
            timings.append(perf_counter()-start)
            print(job,[(r["status"],r["reason"],r["replay"]) for r in data["rows"]],flush=True)
        estimate = sum(a*b for a,b in zip(timings,[200,60,30]))
        print("serial estimate",estimate)
        save(ROOT/"pilot.json",dict(seconds=timings,estimate=estimate))
        save(file,m)
        return
    if file.read_bytes()!=encode(m):
        raise ValueError("manifest mismatch")
    todo = []
    for job in JOBS:
        f = path(*job)
        if not f.exists():
            todo.append(job)
        elif "error" in read(*job,uid):
            if not retry:
                raise ValueError(f"inspect {job} before --retry")
            os.replace(f,f.with_suffix(f".{perf_counter()}.failed"))
            todo.append(job)
    todo.sort(key=lambda x:x[1]%60)
    print("pending",len(todo),flush=True)
    start = perf_counter()
    done = 0
    with ProcessPoolExecutor(workers) as pool:
        active = set()
        while active or todo:
            while todo and len(active)<workers:
                active.add(pool.submit(execute,todo.pop(0),uid))
            finished,active = wait(active,return_when=FIRST_COMPLETED)
            for f in finished:
                job,error,status = f.result()
                done += 1
                if error:
                    raise RuntimeError(error)
                if done%10==0 or "FAILED" in status or not active:
                    print(done,job,status,"ETA",round((perf_counter()-start)*(len(todo)+len(active))/done),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pilot",action="store_true")
    p.add_argument("--retry",action="store_true")
    p.add_argument("--workers",type=int,choices=range(1,7),default=2)
    study(**vars(p.parse_args()))
