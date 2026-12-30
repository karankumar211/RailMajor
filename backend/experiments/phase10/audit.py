"""Read-only audit of the historical simulation cohort."""
from pathlib import Path
import json
import pyarrow.parquet as pq
import pandas as pd
from experiments.phase8.core import sha,save

ROOT = Path(__file__).parent
OLD = ROOT.parent/"phase9"


def audit():
    hashes = json.loads((OLD/"artifact_checksums.json").read_bytes())
    for name,h in hashes.items():
        if sha((OLD/name).read_bytes())!=h:
            raise ValueError(name)
    out = {}
    for path in sorted(OLD.glob("*.parquet")):
        f = pq.ParquetFile(path)
        fields = {x.name:dict(type=str(x.type),nullable=x.nullable,nulls=0) for x in f.schema_arrow}
        last = {}
        bad = 0
        # Every ordinal starts at zero and increments within an episode.
        for b in f.iter_batches():
            for k in fields:
                fields[k]["nulls"]+=b.column(k).null_count
            for e,j in zip(b.column("episode").to_pylist(),b.column("ordinal").to_pylist()):
                bad+=int(j!=last.get(e,-1)+1)
                last[e]=j
        out[path.stem]=dict(rows=f.metadata.num_rows,episodes=len(last),ordinal_errors=bad,fields=fields)
    m = pd.read_parquet(OLD/"movement.parquet")
    maps = {x["scenario"]:x["family"] for x in json.loads((OLD/"scenario_manifest.json").read_bytes())}
    m["family"] = m.fingerprint.map(maps)
    m["residual"] = m.target_runtime-((-(-18*m.length//(5*m.speed))*m.weather+99)//100)
    out["audit"]=dict(checked=len(hashes),scenarios=m.fingerprint.nunique(),train_ids=m.train.nunique(),
        duplicate_moves=int(m.duplicated(["episode","train","index"]).sum()),
        invalid_times=int((m["at"]!=m.available).sum()+(m.target_exit<=m.available).sum()),
        censored=int(m.censored.sum()),negative_residual=int((m.residual<0).sum()),
        distribution=json.loads(m.describe(percentiles=[.5,.9,.95,.99]).to_json()),
        groups={k:json.loads(m.groupby(k).agg(n=("episode","size"),scenarios=("fingerprint","nunique"),
        excluded=("censored","sum"),delay=("delay","mean")).to_json()) for k in
        ("family","train_class","policy","censored","direction","mode")})
    save(ROOT/"phase9_audit.json",out)
    print({k:v.get("rows") for k,v in out.items()}, {k:v for k,v in out["audit"].items() if isinstance(v,int)})


if __name__=="__main__":
    audit()
