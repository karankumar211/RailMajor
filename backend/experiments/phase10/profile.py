"""Bounded CPU measurements with no simulator modifications."""
import cProfile
import pstats
import tracemalloc
from time import perf_counter as clock
import numpy as np
import pandas as pd
from prediction.service import extract,assess,score,load_model,cached
from prediction.models import floor,interval
from experiments.phase9.runner import context,Episode,Settings,simple,peak
from experiments.phase9.dataset import tables
from simulation.replay import replay
from app.domain.events import Event
from .generate import ROOT,save


def input_case():
    a = context(32940,False)
    episode = Episode(*a).run()
    journal = []
    for row in episode["events"]:
        journal.append(Event.model_validate(row))
        if row["kind"]=="enter":
            break
    return a[0],replay(a[0],journal),journal,journal[-1].payload.train_id,0,"EDD"


def timing(f,n):
    samples = []
    for _ in range(n):
        start = clock()
        f()
        samples.append((clock()-start)*1000)
    return dict(n=n,median=float(np.median(samples)),p95=float(np.percentile(samples,95)) if n>=20 else None,
                p99=float(np.percentile(samples,99)) if n>=100 else None,mean=float(np.mean(samples)))


def bench():
    args = input_case()
    x = extract(*args)
    cached.cache_clear()
    tracemalloc.start()
    t = clock()
    bundle = cached("runtime")
    cold = clock()-t
    memory = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    result = dict(first_loaded_ms=cold*1000,python_peak_bytes=memory,process_peak=peak(),
        reload=timing(lambda:load_model("runtime"),20),warm=timing(lambda:cached("runtime"),100),
        extraction=timing(lambda:extract(*args),100),batch={})
    print(assess(*args,"runtime"))
    for n in [1,10,20,50,100,200]:
        frame = pd.DataFrame([x]*n)
        pre,model = bundle["model"].steps
        encoded = pre[1].transform(frame)
        point = model[1].predict(encoded)+floor(frame,"runtime")
        def post():
            bound = floor(frame,"runtime")
            return [interval(np.maximum(point,bound),bound,q) for q in bundle["radii"]["ml"].values()]
        def explain():
            return [dict(physical_seconds=v,estimated_increment=p-v) for v,p in zip(floor(frame,"runtime"),point)]
        result["batch"][n]=dict(preprocessing=timing(lambda:pre[1].transform(frame),100),
            inference=timing(lambda:model[1].predict(encoded),100),postprocessing=timing(post,100),
            explanation=timing(explain,100),
            serial_service=timing(lambda:[assess(*args,"runtime") for _ in range(n)],100 if n==1 else 5))
        save(ROOT/"inference_benchmark.json",result)
        print(n,flush=True)


def profile():
    out = []
    for n,spacing in ((20,0),(50,40),(50,0)):
        a = simple(n=n,spacing=spacing)
        prof = cProfile.Profile()
        prof.enable()
        r = Episode(*a,Settings(profile="fixture",wall=60)).run()
        tables(r,a[0])
        prof.disable()
        stats = pstats.Stats(prof)
        functions = [dict(file=file.split("backend")[-1],line=line,name=name,calls=count,self_seconds=own,cumulative=total)
                     for (file,line,name),(_,count,own,total,_) in stats.stats.items()]
        sort = sorted(functions,key=lambda x:-x["cumulative"])
        out.append(dict(n=n,spacing=spacing,seconds=stats.total_tt,status=r["status"],events=len(r["events"]),
          top=sort[:25],own=sorted(functions,key=lambda x:-x["self_seconds"])[:20],
          selected=[x for x in sort if x["name"] in ("reserve","test","order","rank","emit","digest","verify",
                    "tables","transition","check","observe","canonical","reduce_event","encode","online","grant")]))
    save(ROOT/"simulator_profile.json",out)


if __name__=="__main__":
    profile()
    bench()
