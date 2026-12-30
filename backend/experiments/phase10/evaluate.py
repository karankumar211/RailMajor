"""Locked comparisons. Frozen estimators, scenario-cluster bootstrap and calibration."""
from prediction.registry import checked,selection
from prediction.features import VERSION,CATEGORICAL
from prediction.models import predict,calibrate,interval,floor
from .train import (ROOT,clock,save,load,metrics,json,joblib,BytesIO,np,pd,FEATURES,TARGETS,
                    sha,encode,serialize,parquet)


def model_bytes(task,spec):
    return checked(ROOT/"fits"/task/spec["id"]/"artifact",spec["sha"])


def paired(df,task,ml,base):
    actual = df[TARGETS[task]].to_numpy()
    a,b = np.abs(base-actual),np.abs(ml-actual)
    grouped = pd.DataFrame(dict(seed=df.seed,a=a,b=b)).groupby("seed").mean()
    diff = (grouped.a-grouped.b).to_numpy()
    idx = np.random.default_rng(1042).integers(0,len(diff),(4000,len(diff)))
    draws = diff[idx].mean(axis=1)
    den = grouped.a.to_numpy()[idx].mean(1)
    return dict(scenarios=len(diff),rows=len(a),baseline=a.mean(),mae=b.mean(),absolute=a.mean()-b.mean(),
        relative=100*(1-b.mean()/a.mean()) if a.mean() else None,scenario_mean=diff.mean(),
        wins=int(sum(diff>1e-9)),ties=int(sum(abs(diff)<=1e-9)),losses=int(sum(diff< -1e-9)),
        ci95=np.percentile(draws,[2.5,97.5]).tolist(),
        relative_ci95=np.percentile(100*draws[den>0]/den[den>0],[2.5,97.5]).tolist() if any(den>0) else None)


def bounds(df,task,point,radii):
    y = df[TARGETS[task]].to_numpy()
    result = {}
    for level,radius in radii.items():
        lo,hi = interval(point,floor(df,task),radius)
        covered = (lo<=y)&(y<=hi)
        rates = pd.Series(covered).groupby(df.seed.to_numpy()).mean()
        result[level]=dict(n=len(y),coverage=covered.mean(),width=(hi-lo).mean(),median=np.median(hi-lo),
                            scenario90=float((rates>=.90).mean()))
    return result


def compare(df,task,point,base,radii):
    y = df[TARGETS[task]].to_numpy()
    return dict(n=len(df),mae=np.abs(point-y).mean(),baseline=np.abs(base-y).mean(),
                rmse=np.sqrt(np.mean((point-y)**2)),intervals=bounds(df,task,point,radii))


def evaluate():
    sealed = selection()
    params = sealed["params"]
    train,cal = load("train"),load("calibration")
    validation = json.loads(checked(ROOT/"validation_results.json",sealed["validation_hash"]))
    catalog,calibration,models = {},{},{}
    for task,s in sealed["chosen"].items():
        spec = s["ml"]
        data = model_bytes(task,spec)
        model = models[task] = joblib.load(BytesIO(data))
        version = "eta-1-"+spec["job"][:12]
        out = ROOT/"registry"/version/task
        raw,con = predict(cal,task,spec,model,params)
        base_raw,base = predict(cal,task,s["baseline"],None,params)
        radii = {k:calibrate(abs(pred-cal[TARGETS[task]].to_numpy()),cal.seed)
                 for k,pred in [("ml",con),("baseline",base)]}
        calibration[task]=radii
        parquet(ROOT/"calibration"/(task+"_predictions.parquet"),
                cal[["observation","seed",TARGETS[task]]].assign(raw=raw,ml=con,baseline=base))
        support = {k:(sorted(train[k].unique().tolist()) if k in CATEGORICAL else
                     [float(train[k].min()),float(train[k].max())]) for k in FEATURES}
        files = {"model.joblib":data,"preprocessor.joblib":serialize(model[0]),
                 "calibration.json":encode(radii),"parameters.json":encode(dict(params=params,support=support))}
        for k,v in files.items():
            if (out/k).exists() and (out/k).read_bytes()!=v:
                raise ValueError("immutable version collision")
            save(out/k,v,True)
        catalog[task] = dict(task=task,version=version,identifier=task+"-"+version,feature_schema=VERSION,
            target_schema="movement-1",files={k:sha(v) for k,v in files.items()},selection=s,
            datasets=sealed["data"],dependencies=json.loads((ROOT/"dependency_manifest.json").read_bytes()),
            seeds=json.loads((ROOT/"seed_partitions.json").read_bytes()),scope="synthetic block entry",
            limitations=["fixed templates","uncalibrated simulation","no destination ETA"])
    save(ROOT/"model_registry.json",catalog)
    save(ROOT/"calibration_results.json",calibration)
    # The locked table is opened only after the choices, models, and intervals are fixed.
    results,pairs,robust = {},{},{}
    for name in ("test","wide","shift"):
        frame = load(name)
        if sha((ROOT/name/"data.parquet").read_bytes())!=sealed["data"][name]["sha"]:
            raise ValueError("locked dataset")
        for task,s in sealed["chosen"].items():
            model = models[task]
            raw,point = predict(frame,task,s["ml"],model,params)
            base_raw,base = predict(frame,task,s["baseline"],None,params)
            radii = calibration[task]["ml"]
            output = frame[["observation","seed","family","policy","train_class","target_runtime","target_delay"]].copy()
            output = output.assign(raw=raw,constrained=point,baseline=base,baseline_raw=base_raw)
            for level,rad in radii.items():
                output["low"+level],output["high"+level] = interval(point,floor(frame,task),rad)
            if name=="test":
                pairs[task] = paired(frame,task,point,base)
                scores = {}
                for spec in validation:
                    if spec["task"]!=task:
                        continue
                    m = joblib.load(BytesIO(model_bytes(task,spec))) if spec["ml"] else None
                    start = clock()
                    a,b = predict(frame,task,spec,m,params)
                    scores[spec["id"]]=dict(seconds=clock()-start,**metrics(frame,task,a,b))
                    output[spec["id"]+"_raw"]=a
                    output[spec["id"]]=b
                slices = {}
                for k in ("family","train_class","policy","stochastic","surprise","before_surprise","magnitude"):
                    keys = frame[k] if k!="magnitude" else pd.cut(frame.target_delay,[-1,0,3600,14400,np.inf])
                    slices[k]={str(v):compare(frame.iloc[idx],task,point[idx],base[idx],radii)
                               for v,idx in frame.groupby(keys,observed=True).indices.items()}
                results[task]=dict(scores=scores,slices=slices,intervals=bounds(frame,task,point,radii),
                    baseline_intervals=bounds(frame,task,base,calibration[task]["baseline"]))
                for label,modified in [("missing_optional",frame.assign(load=np.nan,holding=np.nan,previous=np.nan)),
                                       ("unknown_category",frame.assign(policy="UNSEEN"))]:
                    robust[task+"-"+label]=compare(frame,task,predict(modified,task,s["ml"],model,params)[1],base,radii)
            else:
                robust[task+"-"+name]=compare(frame,task,point,base,radii)
            parquet(ROOT/name/(task+"_predictions.parquet"),output)
    save(ROOT/"paired_comparisons.json",pairs)
    save(ROOT/"locked_test_results.json",results)
    save(ROOT/"robustness_results.json",robust)
    print(pairs,calibration)


if __name__=="__main__":
    evaluate()
