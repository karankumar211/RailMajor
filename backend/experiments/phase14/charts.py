"""Render stored results only. Run as experiments.phase14.charts."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .aggregate import ROOT, METHODS, read, table

def main():
    dest=ROOT/"charts"
    dest.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
        "axes.edgecolor":"#bfcbd6","text.color":"#183550","svg.hashsalt":"phase14"})
    rows=table()
    s=read("summary")
    keys=METHODS[1:]
    labels=["Midpoint","Earliest","Low demand","Bounded search"]
    colors=["#58718c","#d07934","#6371c2","#008276"]
    def start(title):
        fig,ax=plt.subplots(figsize=(11,6.4))
        fig.subplots_adjust(left=.16,bottom=.17,right=.97,top=.84)
        fig.text(.04,.94,"RAILOPT    /    14     +     SYNTHETIC MAINTENANCE",fontsize=10,color=colors[-1])
        fig.text(.04,.88,title,fontsize=18,weight="bold")
        ax.set_axisbelow(True)
        return fig,ax
    def save(name,note):
        fig.text(.04,.045,note,fontsize=10)
        fig.savefig(dest/(name+".png"),dpi=300)
        fig.savefig(dest/(name+".svg"),metadata={"Date":None})
        plt.close(fig)
    for key,title,unit in [
        ("weighted","Mean weighted delay","priority-seconds"),
        ("total","Mean total train delay","seconds"),
        ("runtime","Time to evaluate maintenance","seconds per scenario"),
        ("affected","Trains with changed schedules","trains per scenario")]:
        fig,ax=start(title)
        bars=ax.barh(labels,[s[k][key] for k in keys],color=colors,height=.6)
        ax.bar_label(bars,labels=[f"{v.get_width():,.2f}" for v in bars],padding=6)
        ax.margins(x=.22)
        ax.invert_yaxis()
        ax.grid(axis="x",alpha=.2)
        ax.set_xlabel(unit)
        save(key,"24 matched cases   /   Includes reference cost in runtime. Changes measured against no new work.")
    for key,title in [("family","Weighted delay by scenario family"),("classes","Mean delay by train class"),("jobs","Weighted delay by number of requests")]:
        fig,ax=start(title)
        cats=list(s["optimized"][key])
        x=np.arange(len(cats))
        for i,k in enumerate(keys):
            y=[s[k][key][c] for c in cats]
            if key=="classes":y=[z["mean"] for z in y]
            ax.bar(x+.2*(i-1.5),y,.19,label=labels[i],color=colors[i])
        ax.set_xticks(x,cats)
        ax.set_ylabel("seconds per train" if key=="classes" else "priority-seconds per scenario")
        ax.legend(ncol=4,frameon=False,loc="upper center")
        ax.margins(y=.24)
        save(key,"24 scenarios   /   Four per family   /   Twelve per request count   /   480 train observations per policy")
    fig,ax=start("Additional weighted delay against no new work")
    for i,k in enumerate(keys):
        y=[r["additional"] for r in rows if r["method"]==k]
        ax.scatter(np.arange(len(y))+.13*(i-1.5),y,label=labels[i],color=colors[i])
    ax.axhline(0,color="#334455",lw=1)
    ax.set_xticks(range(24),[str(r["seed"])[-2:] for r in rows if r["method"]=="optimized"])
    ax.set_xlabel("Seed suffix (261xx)")
    ax.set_ylabel("priority-seconds")
    ax.legend(ncol=4,frameon=False)
    ax.margins(y=.25)
    save("additional","Negative values reflect incumbent differences under limited search. They cannot establish a benefit from closures.")
    for seed in (26101,26111):
        r=read(f"cases/{seed}")["result"]
        fig,ax=start(f"Maintenance windows    /    seed {seed}")
        for i,k in enumerate(keys):
            o=r["options"][0] if k=="optimized" else r["search"][k]["option"]
            for j,w in enumerate(o["windows"]):
                req=next(q for q in r["requests"] if q["id"]==w["request"])
                y=i+.32*j
                ax.barh(y,(req["latest"]-req["earliest"])/60,left=req["earliest"]/60,height=.26,color="#e3ebf2")
                ax.barh(y,w["duration"]/60,left=w["start"]/60,height=.26,color=colors[i])
                ax.text(-2,y,w["request"],ha="right",va="center",fontsize=9)
        ax.set_yticks(np.arange(4)+.16,labels)
        ax.set_xlim(-48,360)
        ax.set_xticks(range(0,361,60))
        ax.invert_yaxis()
        ax.set_xlabel("Minutes from scenario origin    /    pale bands show permitted intervals")
        save(f"timeline_{seed}","New closures only     |     "+"     |     ".join(q["id"]+"     "+q["resource"] for q in r["requests"]))
if __name__=="__main__":
    main()
