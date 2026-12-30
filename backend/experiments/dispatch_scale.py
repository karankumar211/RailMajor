import json
import os
import platform
from pathlib import Path
from statistics import median
import tracemalloc
from .validation_cases import fixture
from app.services.dispatch.dispatcher import dispatch,POLICIES,Limits


def measure(n,dense,policy):
    s,state,_,p,h,end=fixture(n,0 if dense else 40,parallel=dense,junction=dense)
    args=(s,state,h,p,end,policy,Limits())
    samples=[]
    for _ in range(3):
        result=dispatch(*args)
        samples.append(result["times_ms"])
    tracemalloc.start()
    dispatch(*args)
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    r=result["report"]
    return dict(n=n,dense=dense,policy=policy,samples=samples,
                median_ms={k:median(x[k] for x in samples) for k in samples[0]},
                peak_bytes=peak,status=result["status"],events=result["events"],attempts=result["attempts"],
                completed=r.metrics.completed if r else 0,verdict=r.verdict if r else None,
                diagnostics=result["diagnostics"])


if __name__=="__main__":
    rows=[]
    for n in (10,20,50,100,200):
        for dense in (False,True):
            for policy in POLICIES:
                rows.append(measure(n,dense,policy))
        print(n,flush=True)
    data=dict(cpu=platform.processor(),logical_processors=os.cpu_count(),platform=platform.platform(),
              python=platform.python_version(),rows=rows)
    Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(len(rows),sum(r["verdict"]=="VALID" for r in rows))
