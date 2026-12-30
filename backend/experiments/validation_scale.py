"""Separate untimed fixture setup, end-to-end samples, phase timing and allocation passes."""
import json
import os
import platform
from pathlib import Path
from statistics import median
from time import perf_counter
import tracemalloc
from app.services.validation import validator as v
from .validation_cases import fixture


def measure(n,dense):
    start = perf_counter()
    args = fixture(n,0 if dense else 40,parallel=dense,junction=dense,capacity=n)
    setup = perf_counter()-start
    samples = []
    for _ in range(5):
        t = perf_counter()
        result = v.validate(*args)
        samples.append(1000*(perf_counter()-t))
        if result.verdict!="VALID":
            raise ValueError(result.violations[:1])
    s,state,plan,policy,history,horizon = args
    parts = []
    for _ in range(5):
        a = v.Audit(s,state,plan,policy,horizon)
        v.integrity.check(a,history)
        row = {}
        for key,fn in (("route",v.routes.check),("timing",v.timing.check),
                       ("resource",v.resources.check),("objective",v.objective.evaluate)):
            t = perf_counter()
            value = fn(a)
            row[key] = 1000*(perf_counter()-t)
        t = perf_counter()
        v.report(a,history,value)
        row["report"] = 1000*(perf_counter()-t)
        parts.append(row)
    tracemalloc.start()
    v.validate(*args)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(trains=n,dense=dense,setup_ms=1000*setup,samples_ms=samples,median_ms=median(samples),
                components_ms={k:median(x[k] for x in parts) for k in parts[0]},peak_bytes=peak,
                occupations=sum(len(c.occupations) for c in plan.trains),violations=len(result.violations))


if __name__=="__main__":
    data = dict(python=platform.python_version(),platform=platform.platform(),cpu=platform.processor(),
                logical_processors=os.cpu_count(),rows=[measure(n,d) for d in (False,True) for n in (10,20,50,100,200)])
    Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(data["cpu"],[(r["trains"],r["dense"],round(r["median_ms"],2)) for r in data["rows"]])
