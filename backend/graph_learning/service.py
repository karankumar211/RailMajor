"""Read-only inference over trusted local state dictionaries."""
import json,io,time
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from .graph import build,SCHEMA
from .models import Net,tensors,t
from .cycles import cycles
from .trust import PIN

ROOT=Path(__file__).resolve().parents[1]/"experiments"/"phase11"

def registry():
    data=(ROOT/"model_registry.json").read_bytes()
    if sha256(data).hexdigest()!=PIN:
        raise ValueError("registry integrity")
    return json.loads(data)

@lru_cache(maxsize=1)
def load():
    reg=registry()
    row=reg["model"]
    raw=(ROOT/"fits"/(row["key"]+".pt")).read_bytes()
    if sha256(raw).hexdigest()!=row["sha"]:
        raise ValueError("model integrity")
    state=t.load(io.BytesIO(raw),weights_only=True,map_location="cpu")
    model=Net(row["name"],[state[k] for k in ("mu","sd","zm","zs")],row["width"])
    model.load_state_dict(state)
    return model.eval(),reg

@t.inference_mode()
def infer(g,config):
    start=time.perf_counter()
    reason=None
    if g["schema"]!=SCHEMA or g["features_version"]!=1 or g["version"]!=1 or g["time"]!=0:
        reason="unsupported observation"
    elif len(g["trains"]) !=20 or g["horizon"]!=86400 or (config.spacing,config.headway,config.block_speed_kmh)!=(300,180,130):
        reason="out of scope"
    elif any(not x[11] for x in g["x"]):
        reason="missing length"
    model_id=None
    if not reason:
        try:
            model,reg=load()
            logits=model(tensors(g))
            if not t.isfinite(logits).all(): raise ValueError("numeric")
            probs=t.sigmoid(logits/reg["temperature"]).tolist()
            raw=logits.tolist()
            model_id=reg["id"]
        except (ValueError,OSError,RuntimeError,KeyError):
            reason="unavailable verified model"
    if reason:
        probs=raw=[None]*len(g["pairs"])
    components=cycles(g,probs) if not reason else []
    blocked={n for c in components for n in c}
    output=[]
    for q,p,z in zip(g["pairs"],probs,raw):
        i,j=q["key"][:2]
        why=reason or ("cycle" if i in blocked or j in blocked else
                       "uncertain" if max(p,1-p)<reg["threshold"] else None)
        output.append(dict(key=q["key"],logit=z,score=p,abstained=bool(why),reason=why,
            fallback="EDD" if why else None,a_first=bool(q["votes"][2]) if why else p>.5,
            evidence=dict(priority_delta=g["x"][i][1]-g["x"][j][1],delay_delta=g["x"][i][2]-g["x"][j][2],
                          overlap=q["features"][4])))
    return dict(advisory=True,validated=False,model=model_id,diagnostic=reason,cycles=components,
        predictions=output,seconds=time.perf_counter()-start,
        **{k:g[k] for k in ("scenario","state","time","version","schema","horizon","trains","resources")})



