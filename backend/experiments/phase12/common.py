from pathlib import Path
import json
from time import perf_counter
from collections import Counter
import numpy as np
from experiments.phase11.teacher import inputs,save,encode,digest,axes
from experiments.phase9.runner import shocks
from railway_rl.environment import RailEnv,Settings,SCALE

ROOT=Path(__file__).parent
SPLITS=dict(pilot=(36000,6),train=(36120,36),validation=(45600,12),test=(49200,24),
            surprise=(49320,6),shift=(49440,6))

def seeds(group):
    a,n=SPLITS[group]
    return range(a,a+n)

def factory(seed,options):
    if seed is None: seed=36000
    surprise=seed in seeds("surprise")
    return inputs(seed,seed in seeds("shift")),Settings(seed=seed+3000000,stochastic=surprise,
        run_extra=0,dwell_extra=0,release_extra=0,unexpected=shocks(seed,True) if surprise else ())

def summary(r):
    m=r["metrics"]
    return dict(status=r["status"],reason=r["reason"],verdict=r["validation"],
        violations=r["findings"],seconds=r["seconds"],initial=r["initial"],final=r["final"],
        **{k:m[k] for k in ("completed","unfinished","total","weighted","maximum","holding","throughput")},
        journeys=[(j["train_class"],j["delay"]) for j in m["journeys"]])

def rollout(args,cfg,policy=None,seed=42,unmasked=False):
    start=perf_counter()
    rng=np.random.default_rng(seed)
    env=RailEnv(lambda *_:(args,cfg))
    obs,_=env.reset(seed=seed)
    rewards=[]
    times=[]
    invalid=0
    while True:
        mask=env.action_masks()
        tick=perf_counter()
        if policy is None:
            a=int(rng.choice(np.flatnonzero(mask)))
        else:
            a=int(policy(obs,None if unmasked else mask))
        times.append(perf_counter()-tick)
        if not mask[a]:
            invalid+=1
            a=int(np.flatnonzero(mask)[0])
        obs,r,term,trunc,info=env.step(a)
        rewards.append(r)
        if term or trunc:break
    ep=env.ep
    result=dict(summary(env.result),actions=ep.history_log,rewards=rewards,valid=info["valid"],
        blocked=ep.probes,illegal=env.illegal+invalid,policy_time=sum(times),timings=times,
        runtime=perf_counter()-start,reward=sum(rewards))
    env.close()
    return result

if __name__=="__main__":
    for seed in seeds("pilot"):
        r=rollout(*factory(seed,{}))
        print(seed,r["status"],r["reason"],len(r["actions"]),r["blocked"],r["weighted"],r["runtime"])
