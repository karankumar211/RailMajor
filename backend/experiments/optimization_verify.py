"""Phase 7 development checks only. No held-out data."""
import json
import hashlib
import platform
from pathlib import Path
from collections import Counter
from typing import get_args
import ortools
from app.domain.scenario import Family,Configuration
from app.services.enrichment import derive,generate_scenario
from app.services.twin.reducer import replay
from app.services.optimization.service import optimize,Config,VERSION
from .digital_twin_stress import sequence


def development(i):
    s0=generate_scenario(Configuration(family=get_args(Family)[i%6],seed=20000+i))
    d=derive(s0)
    s=d.scenario
    events=[]
    for event in sequence(s,f"dev-{i}"):
        events.append(event)
        if event.kind==("initialize","release","hold_start")[(i//6)%3]:
            break
    return s,replay(s,events),tuple(events),d.policy


def evaluate(args,cfg):
    s,state,events,p=args
    original=s.canonical(),state.model_dump_json(),repr(events)
    out=optimize(*args,cfg)
    assert original==(s.canonical(),state.model_dump_json(),repr(events))
    report=out["report"]
    if report:
        assert report.scenario_id==state.scenario_id and report.snapshot_fingerprint==state.snapshot_fingerprint
    base={name:dict(status=b["status"],value=b["metrics"].weighted_delay if "metrics" in b and
              b["verdict"]=="VALID" and b["metrics"].full_scope else None,record=b.get("record"))
          for name,b in out["baselines"].items()}
    raw=report.metrics.weighted_delay if report else None
    return dict(seed=s.config.seed,family=s.config.family,version=state.state_version,
                scenario=s.fingerprint,snapshot=state.snapshot_fingerprint,policy=out["policy"],
                config=cfg.model_dump(),config_hash=out["configuration"],model_hash=out.get("model_hash"),
                construction=out["construction"],reason=out["reason"],counts=out["counts"],
                solver=out["stats"],hint=out["hint"],hint_status=out["hint_status"],
                verdict=report.verdict if report else None,raw=raw,record=report.validation_id if report else None,
                candidate=report.candidate_fingerprint if report else None,baselines=base,
                delta={k:raw-b["value"] for k,b in base.items() if raw is not None and b["value"] is not None},
                fallback=bool(out["fallback"]),selected=out["selected"],
                final=out["fallback"]["report"].metrics.weighted_delay if out["fallback"] else raw if out["selected"] else None,
                times=out["times"])


def context():
    return dict(python=platform.python_version(),ortools=ortools.__version__,model=VERSION,
                platform=platform.platform(),processor=platform.processor(),generator="corridor-1",profile="research-1",
                locks={k:hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in ("requirements.lock","requirements-dev.lock")})


if __name__=="__main__":
    rows=[]
    warm=[]
    for i in range(60):
        args=development(i)
        cfg=Config(horizon=86400,seconds=.5,deterministic=.1)
        rows.append(evaluate(args,cfg))
        if i in (0,1,2,9,10,11):
            warm.append(rows[-1])
            for name in ("COLD","EDD","STATIC"):
                warm.append(evaluate(args,cfg.model_copy(update={"warm":name})))
        if i%10==9:
            print(len(rows),flush=True)
    Path(__file__).with_suffix(".json").write_text(json.dumps(dict(context=context(),rows=rows,warm=warm),indent=2)+"\n")
    print(Counter((x["reason"],x["verdict"]) for x in rows))
    assert {x["family"] for x in rows if x["verdict"]=="VALID"}==set(get_args(Family))
