"""Validation-only learning curves and diagnostics for the sealed specification."""
from sklearn.inspection import permutation_importance
from prediction.registry import selection,checked
from prediction.features import GROUPS
from prediction.models import predict,fit
from .train import ROOT,serialize,clock,FEATURES,TARGETS,save,load,metrics,json,joblib,BytesIO,np


def study():
    train,val = load("train"),load("validation")
    freeze = selection()
    curves,ablations,importance = [],[],{}
    for task,s in freeze["chosen"].items():
        spec = s["ml"]
        model = joblib.load(BytesIO(checked(ROOT/"fits"/task/spec["id"]/"artifact",spec["sha"])))
        sub = val[val.seed.isin(sorted(val.seed.unique())[:12])]
        start = clock()
        def score(est,df,y):
            return -np.abs(predict(df,task,spec,est,None)[1]-y).mean()
        result = permutation_importance(model,sub[FEATURES],sub[TARGETS[task]],scoring=score,
                                        n_repeats=3,random_state=1042,n_jobs=1)
        linear = next(v for v in json.loads(checked(ROOT/"validation_results.json",freeze["validation_hash"]))
                      if v["task"]==task and v["id"]=="Linear-0-residual")
        lm = joblib.load(BytesIO(checked(ROOT/"fits"/task/linear["id"]/"artifact",linear["sha"])))
        importance[task] = dict(permutation=dict(zip(FEATURES,result.importances_mean.tolist())),
            std=dict(zip(FEATURES,result.importances_std.tolist())),
            forest=dict(zip(model[0].get_feature_names_out(),model[-1].feature_importances_.tolist())),
            coefficients=dict(zip(lm[0].get_feature_names_out(),lm[-1].coef_.tolist())),
            seconds=clock()-start,n=len(sub))
        save(ROOT/"explainability_results.json",importance)
        for n in [25,50,100,200,300]:
            df = train[train.seed.isin(sorted(train.seed.unique())[:n])]
            start = clock()
            fitted = fit(df,task,spec)
            row = dict(task=task,n=n,seconds=clock()-start,bytes=len(serialize(fitted)))
            for k,x in [("train",df),("validation",val)]:
                row[k]=metrics(x,task,*predict(x,task,spec,fitted,None))["mae"]
            curves.append(row)
            save(ROOT/"learning_curves.json",curves)
        for key in ["full","disruption","congestion","history","train","policy","physical"]:
            cols = GROUPS[key] if key=="physical" else [k for k in FEATURES if k not in GROUPS.get(key,[])]
            start = clock()
            fitted = fit(train,task,spec,cols)
            ablations.append(dict(task=task,group=key,cols=cols,seconds=clock()-start,
                **metrics(val,task,*predict(val,task,spec,fitted,None))))
            save(ROOT/"ablation_results.json",ablations)
        print(task,"done",flush=True)


if __name__=="__main__":
    study()
