"""Measured visual summaries. Scatter coordinates and bar data drive both renderers."""
from html import escape
import numpy as np
import pandas as pd
from experiments.phase8.charts import layout,svg
from .data import ROOT,save,json,load


def read(key):
    return json.loads((ROOT/(key+".json")).read_bytes())


def hist(x,n=10):
    counts,edges=np.histogram(x,n)
    return {f"{a:.1f} to {b:.1f}":int(v) for a,b,v in zip(edges,edges[1:],counts)}


def scatter(n,title,unit,x,y,identity=True):
    xmax,ymax = float(max(x)),float(max(y))
    if identity:
        xmax=ymax=max(xmax,ymax)
    points = [[100+900*float(a)/xmax,560-430*float(b)/ymax] for a,b in zip(x,y)]
    return dict(number=f"{n:02}",title=title,unit=unit,height=670,points=points,
                xmax=f"{xmax:.1f}",ymax=f"{ymax:.1f}",identity=identity)


def vector(p):
    if "bars" in p:
        return svg(p)
    dots = "".join(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="3.5"/>' for a,b in p["points"])
    line = '<path stroke="#ae512e" stroke-width="2" d="M100 560 L1000 130"/>' if p["identity"] else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="670">
<rect width="100%" height="100%" fill="white"/><g font-family="Arial" fill="#12283f">
<text x="30" y="50" font-size="32" font-weight="bold">{escape(p['title'])}</text>
<text x="30" y="86" font-size="20">{escape(p['unit'])}</text>
<path stroke="#8897a2" fill="none" d="M100 130 V560 H1000"/>{line}
<g fill="#086c72" opacity=".65">{dots}</g><g font-size="18"><text x="10" y="140">{p['ymax']}</text>
<text x="950" y="590">{p['xmax']}</text><text x="80" y="590">0</text>
<text x="30" y="645">RailOpt AI / Phase 10 / {p['number']}</text></g></g></svg>""".encode()


def main():
    data = load("test")
    rows = read("validation_results")
    perf = read("locked_test_results")["runtime"]
    rt,delay = [pd.read_parquet(ROOT/"test"/(k+"_predictions.parquet")) for k in ("runtime","delay")]
    p = []
    def bar(title,unit,values):
        p.append(layout(len(p)+1,title,unit,values))
    bar("Next-station delay distribution","test movements by observed seconds",hist(data.target_delay))
    bar("Physical running-time residual","test movements by seconds above minimum",hist(data.target_runtime-data.minimum))
    corr = read("exploration")["correlations"]["residual"]
    pairs = sorted(((k,v) for k,v in corr.items() if v is not None and k not in ("target_delay","target_runtime","residual")),
                   key=lambda pair:-abs(pair[1]))[:10]
    bar("Feature correlation","training Pearson correlation with physical residual",dict(pairs))
    ids = ["physical","median","Linear-0-residual","Ridge-1-residual","Forest-1-direct","Forest-1-residual",
           "Hist-1-residual","XGB-1-residual"]
    for kind in ("mae","rmse"):
        bar("Running time / "+kind.upper(),"locked test seconds / selected grid examples",
            {k:perf["scores"][k][kind] for k in ids})
    for i,x,k in [(6,rt,"runtime"),(7,delay,"delay")]:
        p.append(scatter(i,"Predicted and observed "+k,"x observed seconds / y predicted seconds / every 13th test movement",
                         x["target_"+k][::13],x.constrained[::13]))
    bar("Signed error distribution","runtime predictions minus observations / seconds",hist(rt.constrained-rt.target_runtime))
    for k in ("family","train_class"):
        bar("Running-time error by "+k.replace("_"," "),"mean absolute error in seconds",
            {name:v["mae"] for name,v in perf["slices"][k].items()})
    bar("Learning curve","validation MAE in seconds / runtime forest",
        {str(r["n"])+" scenarios":r["validation"] for r in read("learning_curves") if r["task"]=="runtime"})
    bar("Residual feature importance","permutation increase in validation MAE / seconds",
        dict(sorted(read("diagnostics")["residual_importance"].items(),key=lambda item:-abs(item[1]))[:10]))
    bar("Feature ablation","validation MAE in seconds / remove group unless full or physical only",
        {r["group"]:r["mae"] for r in read("ablation_results") if r["task"]=="runtime"})
    for k in ("coverage","width"):
        bar("Prediction interval "+k,"test movements / "+("percent inside bounds" if k=="coverage" else "mean width in seconds"),
            {name+" "+level+"%":v[k]*(100 if k=="coverage" else 1)
             for name,m in [("Forest",perf["intervals"]),("Median",perf["baseline_intervals"])] for level,v in m.items()})
    bar("Distribution shift","raw model MAE in seconds / runtime",
        {k[8:]:v["mae"] for k,v in read("robustness_results").items() if k.startswith("runtime-")})
    bar("Read-only prediction latency","median serial service milliseconds / repeated observation",
        {str(k)+" calls":v["serial_service"]["median"] for k,v in sorted(read("inference_benchmark")["batch"].items(),key=lambda x:int(x[0]))})
    z = [r for r in rows if r["ml"] and r["task"]=="runtime"]
    p.append(scatter(18,"Model size and accuracy","x serialized KiB / y validation MAE in seconds / 18 runtime candidates",
        [r["bytes"]/1024 for r in z],[r["mae"] for r in z],False))
    bar("Censoring by cohort","movement count with no observed outcome",
        {"Phase 9":read("phase9_audit")["audit"]["censored"],**{k:v["excluded"] for k,v in read("dataset_manifest").items()}})
    prof = read("simulator_profile")[-1]
    bar("Contended 50-train profile","cumulative seconds / nested costs overlap",
        {k:max(v["cumulative"] for v in prof["selected"] if v["name"]==k)
         for k in ["online","reserve","test","digest","tables","emit","verify"]})
    save(ROOT/"charts/source.json",p)
    for row in p:
        save(ROOT/"charts"/(row["number"]+".svg"),vector(row),True)


if __name__=="__main__":
    main()
