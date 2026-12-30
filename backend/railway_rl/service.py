"""Read-only offline proposal. No dispatch or persistence hooks."""
from time import perf_counter
from pathlib import Path
from hashlib import sha256
import json
from app.services.validation.contracts import digest
from app.services.validation.validator import validate
from .environment import RailEnv,Settings,VERSION,N,WIDTH
from .policy import load_policy
from .trust import PIN

ROOT=Path(__file__).resolve().parents[1]/"experiments"/"phase12"
def registry():
    raw=(ROOT/"registry.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN:raise ValueError("registry integrity")
    r=json.loads(raw)
    if (r["version"],r["trains"],r["width"],r["architecture"])!=(VERSION,N,WIDTH,[64,64]):
        raise ValueError("configuration mismatch")
    return r

def active():
    r=registry()
    return r,load_policy((ROOT/"advisory.pt").read_bytes(),r["sha"])

def conventional(args):
    # Capture the untouched Phase 9 execution, including failed attempts in EDD order.
    from types import FunctionType
    from simulation.service import Engine,Episode
    class Capture(Engine):
        def finish(self):
            ep.movement_plan=super().finish()
            return ep.movement_plan
    class EDD(Episode):
        online=FunctionType(Episode.online.__code__,dict(Episode.online.__globals__,Engine=Capture))
    ep=EDD(*args,Settings(policy="EDD"))
    result=ep.run()
    if result["status"]!="COMPLETED" or result["validation"]!="VALID" or result["findings"]:
        return dict(diagnostic=result["reason"] or result["status"],unfinished=result["metrics"]["unfinished"])
    s,st,h,p=args
    report=validate(s,st,ep.movement_plan,p,h,s.config.horizon)
    if report.verdict!="VALID" or not report.metrics.full_scope or report.metrics.completed!=len(s.trains):
        return dict(diagnostic="Independent EDD assessment failed")
    return dict(plan=ep.movement_plan,method="EDD",weighted=report.metrics.weighted_delay,
                record=report.validation_id,validation=report.verdict,final=result["final"])

def candidate(args,method,policy,identifier):
    s,st,h,p=args
    env=RailEnv(lambda *_:(args,Settings()))
    try:
        obs,_=env.reset(seed=0)
        while True:
            mask=env.action_masks()
            a=policy(obs,mask)
            obs,_,term,trunc,info=env.step(a)
            if term or trunc:break
        if not info["valid"]:
            return dict(diagnostic=info["reason"] or info["status"],unfinished=info["unfinished"])
        plan=env.ep.movement_plan.model_copy(update=dict(algorithm=method,
            configuration_fingerprint=digest([VERSION,identifier,method])))
        report=validate(s,st,plan,p,h,s.config.horizon)
        if report.verdict!="VALID" or not report.metrics.full_scope or report.metrics.completed!=len(s.trains):
            return dict(diagnostic="Independent assessment failed")
        return dict(plan=plan,validation=report.verdict,record=report.validation_id,
                    weighted=report.metrics.weighted_delay,method=method,model=identifier)
    finally:
        env.close()

def propose(args):
    s,st,h,p=args
    tick=perf_counter()
    result=dict(advisory=True,approved=False,state=st.snapshot_fingerprint,version=st.state_version,
                scenario=s.fingerprint)
    if (st.state_version!=1 or st.simulation_time or len(s.trains)!=N or
        (s.config.horizon,s.config.spacing,s.config.headway,s.config.block_speed_kmh)!=(86400,300,180,130)):
        return dict(result,diagnostic="Unsupported initial configuration or state")
    reason=None
    try:
        reg,policy=active()
        answer=candidate(args,"MaskedPPO",policy,reg["id"])
        reason=answer.get("diagnostic")
    except (ValueError,OSError,RuntimeError,KeyError):
        reason="Policy unavailable or incompatible"
    if reason:
        answer=conventional(args)
    return dict(result,**answer,fallback_reason=reason,seconds=perf_counter()-tick)
