"""Fit a fixed grid on training scenarios. Seal validation choices before any scoring elsewhere."""
from datetime import datetime,timezone
from io import BytesIO
from time import perf_counter as clock
import joblib
import numpy as np
import pandas as pd
from prediction.models import BASE,fit,predict,baseline_fit,floor
from .generate import GRID,UID,encode,sha,save,ROOT,json,digest,FEATURES,TARGETS
from .data import load,parquet

def metrics(df,task,raw,yhat):
    y = df[TARGETS[task]].to_numpy()
    err = yhat-y
    ae = np.abs(err)
    den = np.sum((y-y.mean())**2)
    bound = floor(df,task)
    by_seed = pd.Series(ae).groupby(df.seed.to_numpy()).mean()
    return dict(n=len(y),scenarios=len(by_seed),mae=ae.mean(),rmse=np.sqrt((err**2).mean()),
        mae_min=ae.mean()/60,rmse_min=np.sqrt((err**2).mean())/60,median=np.median(ae),bias=err.mean(),
        p90=np.percentile(ae,90),p95=np.percentile(ae,95),r2=1-np.sum(err**2)/den if den else None,
        coverage=float(np.isfinite(yhat).mean()),raw_mae=np.abs(raw-y).mean(),changed=int(np.sum(raw<bound)),
        violations=int(np.sum(yhat<bound)),scenario_mae=by_seed.mean(),
        worst_family=pd.Series(ae).groupby(df.family.to_numpy()).mean().max())


def serialize(model):
    buf = BytesIO()
    joblib.dump(model,buf,compress=3)
    return buf.getvalue()


def options(task):
    for name in BASE[task]:
        yield dict(id=name,algorithm=name,ml=False,residual=False,params={})
    for algo,params in GRID.items():
        for j,kwargs in enumerate(params):
            for residual in (False,True):
                yield dict(id=f"{algo}-{j}-"+("residual" if residual else "direct"),
                           algorithm=algo,params=kwargs,ml=True,residual=residual)


def candidate(train,val,task,spec,params):
    start = clock()
    model = fit(train,task,spec) if spec["ml"] else None
    training = clock()-start
    payload = serialize(model) if model else encode(params)
    start = clock()
    raw,con = predict(val,task,spec,model,params)
    elapsed = clock()-start
    result = dict(**spec,task=task,seconds=training,bytes=len(payload),latency=elapsed,sha=sha(payload),
                  **metrics(val,task,raw,con))
    return result,model,payload,raw,con


def rank(row):
    return tuple(row[k] for k in ("violations","mae","p95","worst_family","latency","bytes"))


def run():
    train,val = load("train"),load("validation")
    params = baseline_fit(train)
    rows,errors = [],[]
    freeze = ROOT/"selection.json"
    if freeze.exists():
        from prediction.registry import selection,checked
        sealed = selection()
        if sealed["uid"]!=UID:
            raise ValueError("incompatible experiment")
        records = json.loads(checked(ROOT/"validation_results.json",sealed["validation_hash"]))
        for record in records:
            folder = ROOT/"fits"/record["task"]/record["id"]
            checked(folder/"artifact",record["sha"])
            if json.loads((folder/"result.json").read_bytes())!=record:
                raise ValueError("fit checkpoint mismatch")
        print("frozen, verified",len(records),"fits")
        return
    for task in TARGETS:
        output = val[["observation","seed","target_runtime","target_delay"]].copy()
        for spec in options(task):
            folder = ROOT/"fits"/task/spec["id"]
            report = folder/"result.json"
            if report.exists():
                record = json.loads(report.read_bytes())
                if record["job"]!=digest([UID,task,spec]) or sha((folder/"artifact").read_bytes())!=record["sha"]:
                    raise ValueError("fit integrity")
                pred = pd.read_parquet(folder/"output.parquet")
                raw,con = pred.raw,pred.constrained
            else:
                try:
                    record,model,payload,raw,con = candidate(train,val,task,spec,params)
                except Exception as exc:
                    errors.append(dict(task=task,spec=spec,error=repr(exc)))
                    save(ROOT/"failed_training.json",errors)
                    raise
                record.update(job=digest([UID,task,spec]),timestamp=datetime.now(timezone.utc).isoformat())
                save(folder/"artifact",payload,True)
                parquet(folder/"output.parquet",pd.DataFrame(dict(raw=raw,constrained=con)))
                save(report,record)
            output[spec["id"]+"_raw"]=raw
            output[spec["id"]]=con
            rows.append(record)
            print(task,spec["id"],round(record["mae"],4),flush=True)
        parquet(ROOT/"validation"/(task+"_predictions.parquet"),output)
    selection = {}
    for task in TARGETS:
        group = [r for r in rows if r["task"]==task]
        best,ref = [min((r for r in group if r["ml"]==flag),key=rank) for flag in (True,False)]
        selection[task] = dict(ml=best,baseline=ref,default="ml" if best["mae"]<ref["mae"] else "baseline")
    save(ROOT/"validation_results.json",rows)
    save(ROOT/"baseline_results.json",[r for r in rows if not r["ml"]])
    for key in ("model_training_results","hyperparameter_results"):
        save(ROOT/(key+".jsonl"),b"".join(encode(r)+b"\n" for r in rows if r["ml"]),True)
    save(freeze,dict(chosen=selection,params=params,uid=UID,data=json.loads((ROOT/"dataset_manifest.json").read_bytes()),
        validation_hash=sha((ROOT/"validation_results.json").read_bytes())))


if __name__=="__main__":
    run()
