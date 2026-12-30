"""Pure, entry-time inference. This module never writes to a twin."""
from functools import lru_cache
from math import isfinite
from time import perf_counter as clock
import numpy as np
import pandas as pd
from app.services.validation.contracts import digest
from simulation.replay import replay
from .features import FEATURES,CATEGORICAL,OPTIONAL,VERSION,TARGETS,UNITS,check_keys,features,observed_history
from .registry import load_model,selection
from .trust import ACTIVE
from .models import baseline,floor,interval

cached = lru_cache(maxsize=2)(load_model)


def extract(s,state,history,tid,i,policy):
    if (not history or len(history)!=state.state_version or state.fingerprint!=s.fingerprint or
            state.scenario_id!=history[-1].scenario_id or replay(s,history)!=state):
        raise ValueError("STALE_STATE")
    t = next((t for t in s.trains if t.id==tid),None)
    if t is None:
        raise ValueError("TRAIN")
    pos = next(p for p in state.positions if p.train_id==tid)
    ev = history[-1]
    if (pos.lifecycle!="RUNNING" or pos.stop_index!=i or ev.kind not in ("enter","depart")
            or ev.payload.train_id!=tid or ev.time!=state.simulation_time):
        raise ValueError("ENTRY_SNAPSHOT_REQUIRED")
    resources = {r.id:r for r in s.resources}
    block = next(r for r in state.resources if r.resource_id==pos.resource_id)
    if not any(x.train_id==tid and x.entered==ev.time for x in block.occupants):
        raise ValueError("PHYSICAL_STATE")
    held = total = 0
    for e in history:
        if e.payload and e.payload.train_id==tid:
            if e.kind=="hold_start":
                held=e.time
            if e.kind=="hold_end":
                total+=e.time-held
    downstream = t.stops[i+1].station
    load = sum(x.count for x in state.resources if resources[x.resource_id].station==downstream)
    prev,last = observed_history(t,i,pos.times)
    return features(s,t,i,pos.resource_id,ev.time,ev.time,policy,load,block.count-1,total,prev,last)


def diagnose(row,version=VERSION,units=UNITS):
    check_keys(row)
    if version!=VERSION or units!=UNITS:
        raise ValueError("SCHEMA_OR_UNITS")
    for k,v in row.items():
        if k in CATEGORICAL:
            if not isinstance(v,str) or not v:
                raise ValueError("CATEGORY")
        elif k in OPTIONAL and v is None:
            continue
        elif (type(v) not in (int,float) or not isfinite(v) or
              (k not in ("offset","previous") and v<0)):
            raise ValueError("INVALID_"+k)
    if min(row[k] for k in ("length","train_speed","track_speed","speed","minimum","scheduled","priority"))<=0:
        raise ValueError("NONPOSITIVE")
    if row["weather"]<100 or row["direction"] not in ("UP","DOWN"):
        raise ValueError("PHYSICAL_INPUT")
    if row["speed"]>min(row["track_speed"],row["train_speed"]):
        raise ValueError("SPEED_UNITS")
    required = (-(-18*row["length"]//(5*row["speed"]))*row["weather"]+99)//100
    if row["minimum"]<required:
        raise ValueError("PHYSICAL_FLOOR")


def score(row,task,version=VERSION,units=UNITS,loader=cached):
    if task not in TARGETS:
        raise ValueError("TASK")
    diagnose(row,version,units)
    df = pd.DataFrame([row],columns=FEATURES)
    bound = float(floor(df,task)[0])
    notes = []
    bundle = None
    try:
        if task in ACTIVE:
            bundle = loader(task)
    except (OSError,ValueError,ImportError,EOFError,AttributeError,KeyError):
        notes.append("MODEL_UNAVAILABLE")
    try:
        contract = selection()
        spec = contract["chosen"][task]["baseline"]
        ref = float(max(bound,baseline(df,task,spec["algorithm"],contract["params"])[0]))
    except (OSError,ValueError,KeyError):
        return dict(status="UNAVAILABLE",diagnostics=["NO_TRUSTED_REFERENCE"])
    use = bundle is not None
    if bundle:
        for k,limits in bundle["support"].items():
            v = row[k]
            if v is None:
                notes.append("MISSING_"+k)
                use = False
            elif k in CATEGORICAL and v not in limits:
                notes.append("UNKNOWN_"+k)
                use = False
            elif k not in CATEGORICAL and not limits[0]<=v<=limits[1]:
                notes.append("RANGE_"+k)
        use &= bundle["info"]["selection"]["default"]=="ml"
    point = ref
    status = "BASELINE_FALLBACK"
    model_id = "baseline-"+spec["id"]
    version_id = "entry-1"
    if use:
        try:
            prediction = float(bundle["model"].predict(df)[0])
            if not isfinite(prediction):
                raise ValueError("NONFINITE")
            point = max(bound,prediction+(bound if bundle["info"]["selection"]["ml"]["residual"] else 0))
            model_id,version_id = bundle["info"]["identifier"],bundle["info"]["version"]
            status = "WARNINGS" if notes else "ML"
        except (ValueError,RuntimeError,TypeError):
            notes.append("INFERENCE_FAILED")
            use = False
    radii = bundle["radii"]["ml" if use else "baseline"] if bundle else {}
    return dict(status=status,diagnostics=notes,prediction=point,model=model_id,model_version=version_id,
        baseline=ref,physical_floor=bound,intervals={k:interval(point,bound,r) for k,r in radii.items()},
        evidence=dict(physical_seconds=bound,estimated_increment=point-bound,baseline_increment=ref-bound))


def assess(s,state,history,tid,index,policy,task):
    start = clock()
    identity = dict(scenario=s.fingerprint,state_version=state.state_version,
        snapshot=state.snapshot_fingerprint,at=state.simulation_time,train=tid,index=index,policy=policy,task=task)
    try:
        row = extract(s,state,history,tid,index,policy)
        result = score(row,task)
    except (ValueError,IndexError,StopIteration,KeyError) as exc:
        result = dict(status="UNSUPPORTED",diagnostics=[str(exc)])
    if "prediction" in result:
        value = result.pop("prediction")
        if task=="runtime":
            result.update(predicted_runtime=value,predicted_arrival=state.simulation_time+value)
        else:
            result.update(predicted_delay=value,scheduled_arrival=state.simulation_time-row["offset"])
    return dict(**identity,**result,prediction_id=digest([identity,result]),latency_ms=1000*(clock()-start))
