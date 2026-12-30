"""Repeat in fresh processes to exercise Python hash randomization."""
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
from .baseline_dispatch_benchmark import workload, dispatch, POLICIES, digest


def records():
    results=[]
    for i in (0,1,2,3,4,5,18,19,20,21,22,23):
        args=workload(i)
        s,state,history,_,_=args
        for name in POLICIES:
            original=(s.canonical(),state.model_dump_json(),repr(history))
            out=dispatch(*args,name)
            report=out["report"]
            assert report and report.scenario_id==state.scenario_id and report.fingerprint==s.fingerprint
            assert original==(s.canonical(),state.model_dump_json(),repr(history))
            results.append(dict(i=i,policy=name,plan=report.candidate_fingerprint,verdict=report.verdict,
                                metrics=digest(report.metrics.model_dump()),decisions=digest(out["decisions"]),
                                reservations=digest([asdict(x) for x in out["reservations"]])))
    return results


if __name__=="__main__":
    if "--child" in sys.argv:
        print(json.dumps(records()))
    else:
        seeds=[1,42,777]
        rows=[json.loads(subprocess.check_output([sys.executable,"-m","experiments.dispatch_repeat","--child"],
                env=dict(os.environ,PYTHONHASHSEED=str(seed)),text=True)) for seed in seeds]
        mismatches=sum(x!=y for values in rows[1:] for x,y in zip(rows[0],values,strict=True))
        data=dict(seeds=seeds,per_seed=len(rows[0]),mismatches=mismatches,records=rows)
        Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
        print(len(rows[0]),mismatches)
        assert not mismatches
