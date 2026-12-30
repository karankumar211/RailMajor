from experiments.phase10.charts import scatter,vector
from experiments.phase8.charts import layout
from .select import *
from .teacher import save

def panels():
    plots=[]
    def bar(title,unit,vals):
        plots.append(layout(len(plots)+1,title,unit,vals))
    def xy(title,unit,x,y):
        plots.append(scatter(len(plots)+1,title,unit,x,y,False))
    g=load("pilot")[0]["graph"]
    edges=np.array(g["edges"])
    xy("Example railway graph / adjacency","local node index / source x target, train nodes first",edges[:,0],edges[:,1])
    meta=read("formal")
    xy("Graph sizes","x nodes / y directed edges, including parallel relationships",
       [r["nodes"] for r in meta],[r["edges"] for r in meta])
    bar("Teacher outcomes","formal solver calls",dict(feasible=len(meta),optimal=sum(r["native"]=="OPTIMAL" for r in meta)))
    bar("Validated teacher coverage","accepted fraction by family",{k:r["accepted"]/r["attempts"] for k,r in read("teacher_coverage").items()})
    bar("A precedes B","positive fraction by partition",{k:r["positive"]/r["labels"] for k,r in read("class_balance").items()})
    curve=read("selection")["models"]["typed"]["epochs"]
    bar("Selected model loss","binary cross entropy / sampled epochs",
        {f"{j+1} {name}":float(v) for j,row in enumerate(curve) if j%5==0 for name,v in zip(["train","validation"],row)})
    bar("Learning curve","validation balanced accuracy / training scenarios",
        {str(k):read("learning_curves")[str(k)]["balanced"] for k in (20,40,80,120,192)})
    res=read("locked_test_results")
    for k in ("accuracy","balanced","f1"):
        bar("Locked test / "+k,"pair-level fractions",{name:v[k] for name,v in res.items()})
    bar("Typed model confusion counts","pairs",dict(zip(["TN","FP","FN","TP"],np.array(res["typed"]["matrix"]).flatten().tolist())))
    y,_=truth(load("test"))
    p=json.loads(gzip.decompress((ROOT/"test/predictions.json.gz").read_bytes()))["probabilities"]["typed"]
    x,z,_=sk.roc_curve(y,p)
    xy("Receiver operating characteristic","x false positive rate / y true positive rate",x,z)
    z,x,_=sk.precision_recall_curve(y,p)
    xy("Precision and recall","x recall / y precision",x[::15],z[::15])
    _,x,z=zip(*res["typed"]["bins"])
    xy("Reliability","x mean probability / y observed positive fraction",x,z)
    x,z=zip(*read("calibration_results")["curve"].values())
    xy("Selective classification","x retained fraction / y accuracy",x,z)
    bar("Ablation","validation balanced accuracy, named feature omitted unless model",
        {k:v["balanced"] for k,v in read("ablation_results").items()})
    robust=read("robustness_results")
    bar("Direction interaction","locked pair accuracy",{k:robust[k]["accuracy"] for k in ("following","opposing direction")})
    bar("Robustness","raw model accuracy",{k:robust[k]["accuracy"] for k in ("normal","compound","opposing","maintenance","single","congestion","missing_length","shift")})
    bar("Matched simulation","mean weighted delay / seconds",{k:v["means"]["weighted"] for k,v in read("scheduling_experiment")["summary"].items()})
    bar("Offline inference with tracing","seconds including construction, no API transport",
        {str(v["n"])+(" sparse" if v["spacing"] else " dense"):v["total"] for v in read("inference_benchmark")["rows"]})
    save(ROOT/"charts/source.json",plots)
    for r in plots:
        save(ROOT/"charts"/(r["number"]+".svg"),vector(r).replace(b"Phase 10",b"Phase 11").replace(b"Phase 8",b"Phase 11"),True)
if __name__=="__main__":panels()
