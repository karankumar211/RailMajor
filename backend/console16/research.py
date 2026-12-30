import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/"experiments"


def results():
    def read(n, name):
        return json.loads((ROOT/f"phase{n}"/(name+".json")).read_bytes())

    with (ROOT/"phase8"/"metrics_summary.csv").open() as f:
        dispatch = {r["track"]:float(r["weighted"]) for r in csv.DictReader(f) if r["weighted"]}
    gnn = read(11,"locked_test_results")
    rl = read(12,"test_summary")["methods"]
    data = []
    def chart(name,unit,source,values):
        data.append(dict(name=name,unit=unit,source=source,values=values))

    cost = "priority-s"
    chart("Dispatch & CP-SAT",cost,"08 / metrics_summary.csv",dispatch)
    for task,metrics in read(10,"locked_test_results").items():
        chart("Regression / "+task,"MAE (s)","10 / locked_test_results.json",
              {k:v["mae"] for k,v in metrics["scores"].items()})
    chart("Precedence","accuracy (%)","11 / locked_test_results.json",
          {k:100*v["accuracy"] for k,v in gnn.items()})
    chart("GNN scheduling",cost,"11 / scheduling_experiment.json",
          {k:v["means"]["weighted"] for k,v in read(11,"scheduling_experiment")["summary"].items()})
    chart("Masked PPO",cost,"12 / test_summary.json",{k:v["weighted"] for k,v in rl.items()})
    chart("Hybrid",cost,"13 / summary.json",{k:v["weighted"] for k,v in read(13,"summary")["methods"].items()})
    chart("Maintenance",cost,"14 / summary.json",{k:v["weighted"] for k,v in read(14,"summary").items()})
    chart("Audit verification","ms","15 / results.json",
          {str(v["n"])+" events":v["verify_ms"] for v in read(15,"results")["points"]})
    return dict(charts=data,illegal=rl["PPO"]["illegal"])
