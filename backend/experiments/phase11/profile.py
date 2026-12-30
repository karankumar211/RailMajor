from .select import *
from .teacher import build,inputs
from experiments.phase9.runner import simple,peak
from graph_learning.service import load as active,infer
import tracemalloc

@t.inference_mode()
def run():
    start=perf_counter()
    model,r=active()
    cold=perf_counter()-start
    rows=[]
    for n in [10,20,50,100,200]:
        for spacing in [100,0]:
            row=dict(n=n,spacing=spacing)
            args=simple(n=n,spacing=spacing)
            tracemalloc.start()
            start=perf_counter()
            g=build(*args)
            graph=perf_counter()
            data=tensors(g)
            converted=perf_counter()
            h=model.embed(data)
            forward=perf_counter()
            z=model.logits(h,data)
            scored=perf_counter()
            t.sigmoid(z/r["temperature"]).tolist()
            end=perf_counter()
            row.update(graph=graph-start,tensors=converted-graph,forward=forward-converted,
                scoring=scored-forward,calibration=end-scored,total=end-start,nodes=len(g["x"]),
                edges=len(g["edges"]),pairs=len(g["pairs"]),peak_python=tracemalloc.get_traced_memory()[1],
                peak_process=peak(),scope="offline fixture only")
            tracemalloc.stop()
            rows.append(row)
            print(n,spacing,row["pairs"],row["total"])
    timings=[]
    args=inputs(34002)
    for _ in range(30):
        start=perf_counter()
        result=infer(build(*args),args[0].config)
        assert not result["diagnostic"]
        timings.append(perf_counter()-start)
    save(ROOT/"inference_benchmark.json",dict(cold=cold,rows=rows,service=timings,bytes=r["model"]["bytes"]))

if __name__=="__main__":run()

