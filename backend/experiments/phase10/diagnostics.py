"""Report mechanical offsets separately from learned corrections."""
from sklearn.inspection import permutation_importance
from prediction.registry import load_model
from prediction.models import floor
from .data import load,ROOT,save,json,FEATURES
import numpy as np


def run():
    from time import perf_counter
    val = load("validation")
    small = val[val.seed.isin(sorted(val.seed.unique())[:12])]
    start = perf_counter()
    estimator = load_model("runtime")["model"]
    permutation = permutation_importance(estimator,small[FEATURES],small.target_runtime-small.minimum,
                     scoring="neg_mean_absolute_error",n_repeats=3,random_state=1042,n_jobs=1)
    results = dict(seconds=perf_counter()-start,residual_importance=dict(zip(FEATURES,permutation.importances_mean.tolist())))
    for name in ("train","validation","calibration","test","wide","shift"):
        df=load(name)
        gap = df.target_runtime-df.minimum
        delay = df.target_delay-floor(df,"delay")
        results[name] = dict(negative_slack=int((df.offset+df.minimum<0).sum()),
            equal_residuals=int((gap==delay).sum()),physical_r2=float(1-(gap**2).sum()/((df.target_runtime-df.target_runtime.mean())**2).sum()),
            jitter_mae_at_15=float((gap[df.stochastic]-15).abs().mean()),stochastic=int(df.stochastic.sum()))
    save(ROOT/"diagnostics.json",results)
    print(results["test"])


if __name__=="__main__":
    run()
