"""Frozen scenario-level splits. Store a compact verified entry ledger per job."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
from time import perf_counter
import argparse
import gzip
import json
import os
from statistics import mean
from app.domain.scenario import Configuration,Family
from app.services.enrichment import derive,generate_scenario
from app.services.dispatch.policies import POLICIES
from app.domain.events import Event
from app.services.twin.reducer import replay
from typing import get_args
from experiments.phase8.core import sha,save,encode,digest
from experiments.phase8.runner import axes
from experiments.phase9.runner import shocks
from simulation.service import Episode,Settings
from prediction.features import features,FEATURES,VERSION,TARGETS

ROOT = Path(__file__).parent
SPLITS = dict(train=(33000,300),validation=(45000,60),calibration=(48000,60),
              test=(49000,120),wide=(49500,24),shift=(49620,24))
JOBS = [(name,start+i) for name,(start,n) in SPLITS.items() for i in range(n)]
GRID = dict(Linear=[{}],Ridge=[dict(alpha=a) for a in (1,100)],
            Forest=[dict(n_estimators=24,max_depth=d,min_samples_leaf=20,max_features=.8) for d in (6,12)],
            Hist=[dict(max_iter=75,max_leaf_nodes=n,min_samples_leaf=30,learning_rate=.1) for n in (8,24)],
            XGB=[dict(n_estimators=85,max_depth=d,learning_rate=.1,subsample=.9,reg_lambda=2) for d in (3,6)])
SPEC = dict(splits=SPLITS,grid=GRID,features=FEATURES,version=VERSION,targets=TARGETS,seed=1042,
    curves=[25,50,100,200,300],importance="first 12 validation scenarios, three permutations",
    ranking=["violations","mae","p95","worst_family","latency","bytes"],
    rule="separate validation winners, use baseline unless ML has lower constrained validation MAE",
    uncertainty="split conformal, per-scenario 90th percentile absolute error, higher order statistic",
    jobs=JOBS,policy=list(POLICIES),profiles="one of five deterministic, one surprise, three jitter per 5 rounds",
    sources={str(p):sha(p.read_bytes()) for p in [Path(__file__),Path("prediction/features.py"),
             *sorted(Path("simulation").glob("*.py"))]})
UID = digest(SPEC)


def setup(group,seed):
    start = SPLITS.get(group,(32940,6))[0]
    n = seed-start
    family = get_args(Family)[n%6]
    d = derive(generate_scenario(Configuration(seed=seed,family=family,
        **(dict(block_speed_kmh=110,headway=90,spacing=460) if group=="shift" else {}))))
    s = d.scenario
    events = (Event(scenario_id=f"eta-{seed}",event_id="initial",expected_version=0,time=0,kind="initialize"),)
    regime = (n//6+2*(n%6))%5
    surprise = regime==1
    cfg = Settings(seed=10000000+seed,policy=POLICIES[(n//6+n%6)%5],stochastic=regime!=0 or group=="wide",
        unexpected=shocks(10000000+seed,False) if surprise else (),
        **(dict(run_extra=120,dwell_extra=45,release_extra=80) if group=="wide" else {}))
    return (s,replay(s,events),events,d.policy),cfg


def ledger(s,r,cfg):
    # Join entry observations only with the already completed prefix.
    trains = {t.id:t for t in s.trains}
    blocks = {k.id for k in s.resources if k.kind=="block"}
    visits = {(u["train"],u["index"]):u for u in r["uses"] if u["key"] in blocks}
    entered,previous,rows = {},{},[]
    for e in r["events"]:
        if e["kind"] not in ("enter","arrive"):
            continue
        tid = e["payload"]["train_id"]
        t = trains[tid]
        at = e["time"]
        if e["kind"]=="arrive":
            i,u,row = entered.pop(tid)
            platform = next(k for k in s.resources if k.id==e["payload"]["resource_id"])
            assert platform.station==t.stops[i+1].station and u["end"]==at and not u["censored"]
            assert at-row["at"]>=row["minimum"]>0
            row.update(target_exit=at,target_runtime=at-row["at"],target_delay=max(0,at-t.stops[i+1].arrival))
            previous[tid]=(i+1,row["target_runtime"]-row["scheduled"],row["target_delay"])
            continue
        i,prev,last = previous.get(tid,(0,0,t.initial_delay))
        u = visits[tid,i]
        obs = u["obs"]
        assert tid not in entered and u["start"]==obs["at"]==at and e["payload"]["resource_id"]==u["key"]
        x = features(s,t,i,u["key"],at,obs["available"],cfg.policy,obs["load"],obs["occupancy"],
                     obs["holding"],prev,last,cfg.unexpected)
        assert all(x[k]==obs[k] for k in ("scheduled","delay","speed","weather","index","direction"))
        row = dict(**x,train=tid,block=u["key"],at=at,available=obs["available"],censored=u["censored"],
                   target_runtime=None,target_exit=None,target_delay=None,
                   before_surprise=any(at<d.start for d in cfg.unexpected))
        rows.append(row)
        entered[tid]=(i,u,row)
    assert len(rows)==len(visits) and all(u["censored"] for _,u,_ in entered.values())
    return rows


def produce(group,seed):
    start = perf_counter()
    a,cfg = setup(group,seed)
    s = a[0]
    r = Episode(*a,cfg).run()
    rows = ledger(s,r,cfg)
    return dict(uid=UID,group=group,seed=seed,scenario=s.fingerprint,operational=digest(axes(s)),
        family=s.config.family,episode=r["id"],settings=cfg.model_dump(),status=r["status"],reason=r["reason"],
        completed=r["metrics"]["completed"],violations=r["findings"],rows=rows,seconds=perf_counter()-start)


def location(job):
    return ROOT/"jobs"/job[0]/f"{job[1]}.json.gz"


def read(job):
    d = json.loads(gzip.decompress(location(job).read_bytes()))
    h = d.pop("hash")
    if (d["group"],d["seed"])!=job or d["uid"]!=UID or digest(d)!=h:
        raise ValueError("Corrupt or incompatible job")
    return d


def execute(job):
    result = produce(*job)
    save(location(job),gzip.compress(encode(dict(result,hash=digest(result))),mtime=0),True)


def pilot():
    rows = [produce("pilot",i) for i in range(32940,32946)]
    summary = dict(episodes=len(rows),completed=sum(x["status"]=="COMPLETED" for x in rows),
        usable=sum(not u["censored"] for x in rows for u in x["rows"]),
        censored=sum(u["censored"] for x in rows for u in x["rows"]),
        serial_seconds=mean(x["seconds"] for x in rows)*len(JOBS),
        bytes_estimate=round(mean(len(gzip.compress(encode(x))) for x in rows)*len(JOBS)))
    print(summary)
    save(ROOT/"pilot.json",summary)
    file = ROOT/"experiment_manifest.json"
    if file.exists() and file.read_bytes()!=encode(SPEC):
        raise ValueError("frozen configuration")
    save(file,SPEC)
    save(ROOT/"seed_partitions.json",dict(formal=SPLITS,pilot=[32940,32945],uncertainty_offset=10000000,
                                           reserved_final=[90000,90599]))


def main(workers,retry):
    if (ROOT/"experiment_manifest.json").read_bytes()!=encode(SPEC):
        raise ValueError("source or configuration changed")
    todo = []
    for job in JOBS:
        f = location(job)
        if f.exists():
            read(job)
        elif f.with_suffix(".failed").exists():
            if not retry:
                raise ValueError("use --retry after inspecting failure")
            os.replace(f.with_suffix(".failed"),f.with_suffix(f".retry-{perf_counter()}"))
            todo.append(job)
        else:
            todo.append(job)
    print("pending",len(todo),flush=True)
    start = perf_counter()
    n = 0
    with ProcessPoolExecutor(workers) as pool:
        active = {}
        while todo or active:
            while todo and len(active)<workers:
                job = todo.pop(0)
                active[pool.submit(execute,job)]=job
            for f in wait(active,return_when=FIRST_COMPLETED)[0]:
                job = active.pop(f)
                try:
                    f.result()
                except Exception as exc:
                    save(location(job).with_suffix(".failed"),dict(job=job,error=repr(exc)))
                    raise
                n+=1
                if n%30==0 or not active:
                    print(n,job,"ETA",round((perf_counter()-start)*(len(todo)+len(active))/n),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--workers",type=int,choices=range(1,6),default=2)
    p.add_argument("--retry",action="store_true")
    p.add_argument("--pilot",action="store_true")
    args = p.parse_args()
    if args.pilot:
        pilot()
    else:
        main(args.workers,args.retry)
