from io import BytesIO
from collections import Counter
import pandas as pd
from .generate import ROOT,read,JOBS,SPLITS,save,sha,digest,FEATURES,TARGETS,VERSION,UID,json,Path


def parquet(path,df):
    buf = BytesIO()
    df.to_parquet(buf,index=False,compression="zstd")
    save(path,buf.getvalue(),True)


def frame(partition):
    rows = []
    scenarios = []
    for job in JOBS:
        if job[0]!=partition:
            continue
        x = read(job)
        for i,row in enumerate(x.pop("rows")):
            rows.append(dict(partition=partition,seed=x["seed"],family=x["family"],scenario=x["scenario"],
                episode=x["episode"],observation=f"{x['seed']}-{i}",stochastic=x["settings"]["stochastic"],
                surprise=bool(x["settings"]["unexpected"]),**row))
        scenarios.append(x)
    return pd.DataFrame(rows),scenarios


def consolidate():
    all_scenarios,summary,censor = [],{},{}
    old = json.loads((ROOT.parent/"phase9/scenario_manifest.json").read_bytes())
    seen = {x["signature"] for x in old}
    seen.update(digest(r["axes"]) for r in json.loads((ROOT.parent/"phase8/scenario_manifest.json").read_bytes()))
    for name in SPLITS:
        df,scenarios = frame(name)
        for x in scenarios:
            if x["operational"] in seen or x["violations"]:
                raise ValueError(x["seed"])
            seen.add(x["operational"])
        assert not df.duplicated(["episode","train","index"]).any()
        assert (df.available==df["at"]).all()
        for k in (*TARGETS.values(),"target_exit"):
            assert df[k].isna().equals(df.censored)
        full = df[~df.censored]
        assert (full.target_exit>full.available).all() and (full.target_runtime>=full.minimum).all()
        assert ((full.offset+full.target_runtime).clip(lower=0)==full.target_delay).all()
        all_scenarios+=scenarios
        path = ROOT/name/"data.parquet"
        parquet(path,df)
        summary[name]=dict(scenarios=len(scenarios),episodes=len(scenarios),rows=len(df),usable=len(full),
            excluded=int(df.censored.sum()),sha=sha(path.read_bytes()),policies=dict(Counter(x["settings"]["policy"] for x in scenarios)),
            families=dict(Counter(x["family"] for x in scenarios)),status=dict(Counter(x["status"] for x in scenarios)))
        censor[name]=json.loads(df.groupby(["family","censored"]).delay.agg(["size","mean","max"]).reset_index().to_json(orient="records"))
        if name=="train":
            analysis = df.assign(residual=df.target_runtime-df.minimum)
            save(ROOT/"exploration.json",dict(missing=analysis.isna().sum().to_dict(),
                description=json.loads(analysis.describe(percentiles=[.5,.9,.95,.99]).to_json()),
                dominance={k:float(analysis[k].value_counts(normalize=True).max()) for k in FEATURES},
                correlations=json.loads(analysis[FEATURES+["target_runtime","target_delay","residual"]].corr(numeric_only=True).to_json()),
                groups={k:json.loads(analysis.groupby(k)[["target_runtime","target_delay","residual"]].mean().to_json())
                        for k in ("policy","family","train_class","stochastic")}))
            save(ROOT/"dataset_schema.json",df.dtypes.astype(str).to_dict())
    save(ROOT/"dataset_manifest.json",summary)
    save(ROOT/"scenario_manifest.json",all_scenarios)
    save(ROOT/"censoring_analysis.json",censor)
    save(ROOT/"leakage_audit.json",dict(scenarios=len(all_scenarios),overlaps=0,duplicates=0,negative_residuals=0,
        target_order_violations=0,contract=VERSION,fit="train only"))
    save(ROOT/"feature_contract.json",dict(allowlist=FEATURES,version=VERSION,observation="block entry"))
    save(ROOT/"target_contract.json",dict(version="movement-1",seconds=TARGETS))
    print("verified partitions",len(all_scenarios))


def load(name):
    path = ROOT/name/"data.parquet"
    if sha(path.read_bytes())!=json.loads((ROOT/"dataset_manifest.json").read_bytes())[name]["sha"]:
        raise ValueError("dataset mismatch")
    df = pd.read_parquet(path)
    return df.loc[~df.censored].reset_index(drop=True)


if __name__=="__main__":
    consolidate()
