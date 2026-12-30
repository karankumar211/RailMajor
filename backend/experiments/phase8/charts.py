"""Build a single data series per panel with explicit units and a zero baseline."""
from html import escape
import json
import numpy as np
from .analysis import ROOT, load, save, checksums, LABELS


def distribution(values, edges):
    counts = np.histogram(values, bins=edges)[0]
    return {f"{a:g} to {b:g}":int(n) for a,b,n in zip(edges,edges[1:],counts)}


def panels(s,raw):
    m,g,b,w = (s[k] for k in ("metrics","groups","budgets","warm"))
    labels = [k for k in LABELS if m[k]["available"]]
    for key,title,unit in [("cost","Weighted destination delay","mean weighted seconds"),
                           ("total_delay","Total destination delay","mean seconds")]:
        yield title,unit,{k:m[k][key]["mean"] for k in labels}
    values = [100*(v-r["primary"]["cost"])/v for r in raw if r["primary"]["cost"] is not None
              for v in [r["base"]["EDD"]["cost"]] if v]
    edges = np.linspace(min(-1,min(values)),max(1,max(values)),9).round(3)
    edges[0] -= .001
    edges[-1] += .001
    yield "BEST improvement over EDD","scenarios by percent interval",distribution(values,edges)
    yield "BEST improvement by family","mean percent vs EDD",{k:v["EDD"]["pct"] for k,v in g.items()
        if k not in ("initial","intermediate")}
    yield "BEST paired outcomes","scenarios vs portfolio",{k:s["paired"]["Portfolio"][k] for k in ("wins","ties","losses")}
    yield "Availability and fallback","scenarios",{k:m[k]["available"] for k in ("Cold","BEST","System")}|{
        "BEST fallback":m["System"]["fallback"],"Cold fallback":m["Cold"]["fallback"]}
    yield "Native relative optimality gap","BEST scenarios by percent interval",distribution(
        [100*r["primary"]["relative_gap"] for r in raw if r["primary"]["relative_gap"] is not None],range(0,101,10))
    for field,title in [("cost","Incumbent by search budget"),("reported_bound","Native bound by search budget")]:
        yield title,"mean weighted seconds",{k+" s":b[k][field]["mean"] for k in sorted(b,key=float)}
    yield "Time to first incumbent","mean ms among successes",{k+" s":1000*b[k]["first"]["mean"] for k in sorted(b,key=float)}
    yield "Validated raw availability","scenarios out of 60",{k:w[k]["available"] for k in w}
    for field,title,unit in [("variables","Model size","variables"),("raw_seconds","Warm end-to-end runtime","mean seconds")]:
        yield title,unit,{str(n)+(" sparse" if a else " dense"):s["scale"][f"{n}-{a}"]["warm"][field]["mean"]
            for n in [10,20,50,100,200] for a in [40,0]}
    for field,title,unit in [("mean","Class delay","seconds per train"),("above14400","Long delays","train count above four hours")]:
        yield title,unit,{k+" / "+c:v["delay"][field] for k in ("Portfolio","BEST") for c,v in s["fairness"][k].items()}
    yield "Reference and strengthened bounds","mean weighted seconds",{
        "v1 native":m["Reference"]["reported_bound"]["mean"],"v2 native":m["BEST"]["reported_bound"]["mean"],
        "v2 independent":m["BEST"]["lower"]["mean"],"v2 combined":m["BEST"]["certified"]["mean"]}


def layout(i,title,unit,values):
    lo,hi = min(0,*values.values()),max(1,*values.values())
    x = lambda v: 335+535*(v-lo)/(hi-lo)
    bars = []
    for j,(k,v) in enumerate(values.items()):
        bars.append(dict(label=k,y=138+52*j,x=min(x(0),x(v)),width=abs(x(v)-x(0)),value=v,
                         text=f"{v:,.3f}".rstrip("0").rstrip("."),color="#086c72" if v>=0 else "#af4825"))
    return dict(number=f"{i:02}",title=title,unit=unit,height=196+52*len(bars),zero=x(0),bars=bars)


def svg(panel):
    h = panel["height"]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{h}" viewBox="0 0 1080 {h}">',
             '<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" fill="#12283f">',
             f'<text x="30" y="50" font-weight="bold" font-size="32">{escape(panel["title"])}</text>',
             f'<text x="30" y="88" font-size="21">{escape(panel["unit"])}</text>',
             f'<path stroke="#8595a0" d="M{panel["zero"]} 115 V{h-66}"/>']
    for r in panel["bars"]:
        y = r["y"]
        parts.extend([f'<text x="30" y="{y+7}" font-size="20">{escape(r["label"])}</text>',
                      f'<rect x="{r["x"]}" y="{y-13}" width="{r["width"]}" height="26" fill="{r["color"]}"/>',
                      f'<text x="895" y="{y+7}" font-size="20">{r["text"]}</text>'])
    parts.append(f'<text x="30" y="{h-25}" font-size="16">RailOpt AI   /   Synthetic planning study   /   {panel["number"]}</text></g></svg>')
    return "".join(parts).encode()


if __name__=="__main__":
    raw = [json.loads(x) for x in (ROOT/"formal_results.jsonl").read_bytes().splitlines()]
    figures = [layout(i,*args) for i,args in enumerate(panels(load(ROOT/"statistical_summary.json"),raw),1)]
    save(ROOT/"charts/source.json",figures)
    for p in figures:
        save(ROOT/"charts"/(p["number"]+".svg"),svg(p),True)
    save(ROOT/"artifact_checksums.json",checksums())
