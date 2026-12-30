from .common import *
from railway_rl.service import active,propose
from experiments.phase9.runner import simple,peak
from time import perf_counter
import tracemalloc,torch,psutil

if __name__=="__main__":
    torch.set_num_threads(1)
    process=psutil.Process()
    rss=process.memory_info().rss
    start=perf_counter()
    reg,policy=active()
    load=perf_counter()-start
    env=RailEnv(factory)
    obs,_=env.reset(seed=36000)
    mask=env.action_masks()
    env.close()
    timings=[]
    for _ in range(200):
        tick=perf_counter()
        a=policy(obs,mask)
        timings.append(perf_counter()-tick)
        assert mask[a]
    cases=[]
    for n in (2,5,10,15,20):
        for spacing in (100,0):
            record=rollout(simple(n=n,spacing=spacing),Settings(profile="fixture"),policy)
            cases.append(dict(n=n,spacing=spacing,runtime=record["runtime"],policy=record["policy_time"],
                         status=record["status"],actions=len(record["actions"])))
    full=[]
    for seed in seeds("pilot"):
        result=propose(inputs(seed))
        full.append(dict(seed=seed,seconds=result["seconds"],verdict=result["validation"],method=result["method"]))
    tracemalloc.start()
    result=propose(inputs(36000))
    memory=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    out=dict(cpu_threads=1,cold=load,steps=timings,full=full,fixture=cases,python_peak=memory,
        before_rss=rss,after_rss=process.memory_info().rss,process_peak=peak(),bytes=(ROOT/"advisory.pt").stat().st_size)
    save(ROOT/"inference.json",out)
    print(load,np.percentile(timings,[50,95,99]),memory,full)
