"""Small bounded verification. Native solver memory is outside tracemalloc scope."""
import json
from pathlib import Path
import tracemalloc
from time import perf_counter
from app.services.optimization.model import Model,check_input
from app.services.optimization.service import solve,extract,validate,Config
from .optimization_exact import simple
from .optimization_verify import context,evaluate,development


def measure(n,dense):
    args=s,state,events,p=simple(n=n,spacing=0 if dense else 40)
    cfg=Config(horizon=86400,seconds=.6,deterministic=.1,warm="COLD")
    history=check_input(*args,cfg)
    clock=perf_counter()
    model=Model(s,state,p,cfg,history)
    build=perf_counter()-clock
    solver,stats=solve(model,cfg)
    verdict=cost=validation=extraction=None
    if stats["native"] in ("OPTIMAL","FEASIBLE"):
        start=perf_counter()
        plan=extract(model,solver)
        extraction=perf_counter()-start
        start=perf_counter()
        v=validate(s,state,plan,p,events,cfg.horizon)
        validation=perf_counter()-start
        verdict,cost=v.verdict,v.metrics.weighted_delay
        assert cost==stats["objective"] and verdict=="VALID"
    counts=model.counts()
    del solver,model
    tracemalloc.start()
    model=Model(s,state,p,cfg,history)
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(n=n,dense=dense,counts=counts,build=build,stats=stats,extraction=extraction,
                validation=validation,verdict=verdict,weighted_delay=cost,build_python_peak=peak)


if __name__=="__main__":
    rows=[]
    for n in (10,20,50,100,200):
        for dense in (False,True):
            x=measure(n,dense)
            rows.append(x)
            print(n,dense,x["stats"]["native"],flush=True)
    repeats=[]
    for i in (0,7):
        args=development(i)
        cfg=Config(horizon=86400,seconds=3,deterministic=.005)
        pair=[evaluate(args,cfg) for _ in range(2)]
        repeats.append(dict(index=i,records=pair,matching={k:pair[0][k]==pair[1][k] for k in
                         ("model_hash","candidate","raw","verdict","record")}))
    Path(__file__).with_suffix(".json").write_text(json.dumps(dict(context=context(),rows=rows,repeats=repeats),indent=2)+"\n")
    print([x["matching"] for x in repeats])
