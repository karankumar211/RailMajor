"""Interval-stage benchmark. Memory is Python allocation peak in a separate pass."""
import json
import tracemalloc
from pathlib import Path
from time import perf_counter
from .conflict_detection_stress import resource, use, scan, Disruption


def workload(n, dense):
    resources = [resource("platform",3,name="P"), resource(name="B"),
                 *(resource(name=f"T{i}") for i in range(6))]
    uses = []
    for i in range(n):
        r = resources[i%len(resources)]
        at = i//len(resources)*10
        uses.append(use(f"train{i}",at,at+(95 if dense else 9),r.id,r.kind))
    effects = [Disruption(id="work",target="P",kind="capacity_reduction",capacity=1,
                          start=30,end=230)]
    return resources, uses, effects, 0, n*10


def benchmark():
    for dense in (False,True):
        for n in (100,500,1000,5000,10000):
            args = workload(n,dense)
            start = perf_counter()
            result = scan(*args)
            elapsed = perf_counter()-start
            tracemalloc.start()
            scan(*args)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            start = perf_counter()
            reference = scan(*args,exhaustive=True)
            ref_time = perf_counter()-start
            yield dict(n=n,dense=dense,findings=len(result[0]),optimized_seconds=elapsed,
                       reference_seconds=ref_time,match=result==reference,python_peak_bytes=peak)


if __name__=="__main__":
    rows=list(benchmark())
    print(rows)
    Path(__file__).with_suffix(".json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    assert all(row["match"] for row in rows)
