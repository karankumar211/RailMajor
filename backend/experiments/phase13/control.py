"""Supplemental matched-budget comparison, selected solely by conventional costs."""
from .study import ROOT,inputs,save,json
from hybrid import engine as eng
from time import perf_counter as clock

def audit(seed):
    path=ROOT/"controls"/f"{seed}.json"
    if path.exists():return
    args=inputs(seed)
    result=json.loads((ROOT/"cases"/path.name).read_bytes())["result"]
    records=result["attempts"]
    for opt in result["options"]:
        plan=eng.DispatchPlan.model_validate(opt["plan"])
        report,reason=eng.gate(args,plan)
        assert not reason and report.validation_id==opt["validation_id"]
        assert report.metrics.weighted_delay==opt["weighted"]
    ranked=eng.rank({k:records[k] for k in eng.POLICIES})
    extra={}
    for k in ranked[1:3]:
        if k+"-control" in records:
            extra[k]=records[k+"-control"]
            continue
        plan=eng.dispatch(*args,args[0].config.horizon,k)["plan"]
        assert eng.signature(plan)==records[k]["schedule"]
        start=clock()
        candidate,stats=eng.providers.optimize(args,plan,records[k]["weighted"])
        row=dict(eligible=False,evidence=stats)
        if candidate:
            report,reason=eng.gate(args,candidate)
            row.update(eligible=not reason and report.metrics.weighted_delay==stats["objective"],
                weighted=report.metrics.weighted_delay,verdict=report.verdict,schedule=eng.signature(candidate),
                total=report.metrics.total_delay)
        row["seconds"]=clock()-start
        extra[k]=row
    save(path,dict(revalidated=len(result["options"]),distinct_hints=ranked[:3],additional=extra))

if __name__=="__main__":
    for c in json.loads((ROOT/"manifest.json").read_bytes())["cases"]:audit(c["seed"])
