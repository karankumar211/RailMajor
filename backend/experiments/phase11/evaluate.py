from .select import *
from graph_learning.cycles import cycles
from collections import Counter

def dump(name,obj):
    save(ROOT/(name+".json"),obj)

def calibrated(choice,rows,part):
    data=prep(rows)
    y,l=truth(rows)
    raw=baseline(rows)
    ps=raw.copy()
    for name,r in choice["models"].items():
        z=logits(r,data)
        raw[name]=expit(z)
        ps[name]=expit(z/choice["temperatures"][name])
    results={k:scores(y,p,l) for k,p in ps.items()}
    save(ROOT/part/"predictions.json.gz",gzip.compress(encode(dict(seeds=[r["meta"]["seed"] for r in rows],
         lengths=l,probabilities={k:v.tolist() for k,v in ps.items()},
         raw={k:v.tolist() for k,v in raw.items()})),mtime=0),True)
    return y,l,ps,results,raw

if __name__=="__main__":
    choice=read("selection")
    gnn,ref=choice["gnn"],choice["reference"]
    rows=load("test")
    y,l,ps,res,raw=calibrated(choice,rows,"test")
    dump("locked_test_results",res)
    print({k:round(v["balanced"],4) for k,v in res.items()})
    rng=np.random.default_rng(42)
    diffs={}
    for name in (ref,"MLP","linear"):
        d=np.array(res[gnn]["cases"])-res[name]["cases"]
        diffs[name]=dict(delta=d.mean(),relative=d.mean()/res[name]["scenario"],
            win=int(sum(d>0)),tie=int(sum(d==0)),loss=int(sum(d<0)),
            ci=np.quantile(rng.choice(d,(4000,len(d))).mean(1),[.025,.975]).tolist())
    dump("paired_comparisons",diffs)
    p=ps[gnn]
    curve={}
    for threshold in [.5,.55,.6,.65,.7,.8,.9,.95]:
        ok=np.maximum(p,1-p)>=threshold
        curve[str(threshold)]=[float(ok.mean()),float(((p[ok]>=.5)==y[ok]).mean()) if ok.any() else None]
    dump("calibration_results",dict(before=scores(y,raw[gnn],l),after=res[gnn],curve=curve,
        with_edd=scores(y,np.where(np.maximum(p,1-p)<.6,ps["EDD"],p),l)))
    blocks=np.split(p,np.cumsum(l)[:-1])
    dump("cycle_analysis",[dict(seed=r["meta"]["seed"],components=cycles(r["graph"],b),
        confidence=np.quantile(np.maximum(b,1-b),[0,.5,1]).tolist()) for r,b in zip(rows,blocks)])
    groups={}
    for r,b in zip(rows,blocks):
        g=r["graph"]
        for q,v,label in zip(g["pairs"],b,r["labels"]):
            i,j,k=q["key"][:3]
            for group in (r["meta"]["family"],"opposing direction" if q["features"][5] else "following",
                "class "+str(g["x"][i][-4:].index(1)), "demand "+str(g["x"][k][17])):
                groups.setdefault(group,[]).append(int((v>=.5)==label[0]))
    robust={k:dict(n=len(v),accuracy=np.mean(v)) for k,v in groups.items()}
    robust["shift"]=calibrated(choice,load("shift"),"shift")[3][gnn]
    robust["missing_length"]=scores(y,expit(logits(choice["models"][gnn],prep(rows,"missing"))/choice["temperatures"][gnn]),l)
    dump("robustness_results",robust)
    meta=read("formal")
    dump("teacher_coverage",{k:dict(attempts=len(v),accepted=sum(bool(m["labels"]) for m in v))
         for k in sorted(set(m["family"] for m in meta)) for v in [[m for m in meta if m["family"]==k]]})
    dump("teacher_quality",{k:np.quantile([m[k] for m in meta],[0,.5,1]).tolist()
          for k in ("relative_gap","absolute_gap","objective","bound","wall","seconds")})
    dump("class_balance",{k:{z:sum(m[z] for m in meta if m["part"]==k)
        for z in ("labels","positive","nodes","edges")} for k in spec["splits"]})
    dump("graph_schema",dict(version="precedence-1",nodes=["train","resource"],relations=["request","reverse","occupy","compete","opposite","headway"]))
    dump("feature_contract",dict(node_width=22,pair=["startA","startB","durationA","durationB","overlap","opposite","headway"],eta=False))
    dump("label_contract",dict(key=["trainA","trainB","physical_resource","visitA","visitB"],label=["A_first","startA","endA","startB","endB"]))
    for name in ("train","validation","calibration"):
        calibrated(choice,load(name),name)
