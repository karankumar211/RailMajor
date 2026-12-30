"""Arrow contracts and leakage controls. Store episode results separately from observations."""
from collections import defaultdict
import pyarrow as pa
import pyarrow.parquet as pq
from .runner import encode,ROOT,save,digest,VERSION

S,I,B,F = pa.string(),pa.int64(),pa.bool_(),pa.float64()
BASE = dict(episode=S,scenario=S,fingerprint=S,version=S,policy=S,mode=S,ordinal=I)
FIELDS = dict(
    movement=dict(train=S,key=S,index=I,at=I,available=I,priority=I,direction=S,train_class=S,length=I,
        speed=I,weather=I,restrictions=pa.list_(S),delay=I,scheduled=I,load=I,occupancy=I,holding=I,
        censored=B,target_runtime=I,target_exit=I,target_arrival=I,target_delay=I),
    station=dict(train=S,key=S,index=I,start=I,end=I,censored=B),
    occupation=dict(train=S,key=S,kind=S,start=I,end=I,censored=B),
    decision=dict(time=I,train=S,request=S,index=I,state=S,ready=pa.list_(S),selected=B,blocked=S),
    episode=dict(status=S,start=I,end=I,completed=I,unfinished=pa.list_(S),weighted=I,initial=S,final=S,
                 stochastic=B,seed=I,events=I))
SCHEMA = {name:pa.schema([pa.field(k,t,nullable=k.startswith("target_") or k=="weighted")
          for k,t in {**BASE,**f}.items()],metadata={b"version":VERSION.encode(),b"time":b"scenario seconds"})
          for name,f in FIELDS.items()}


def validate_row(row,known):
    if row["at"]!=row["available"] or row["at"]<0:
        raise ValueError("time")
    targets = [row[k] for k in FIELDS["movement"] if k.startswith("target_")]
    if row["censored"]:
        if any(v is not None for v in targets):
            raise ValueError("invented target")
    elif (any(v is None for v in targets) or row["target_exit"]<=row["available"]
          or row["target_exit"]!=row["target_arrival"] or row["target_runtime"]!=row["target_exit"]-row["at"]):
        raise ValueError("ordering")
    if any(k not in known or not known[k].start<=row["at"]<known[k].end
           or known[k].target!=row["key"] for k in row["restrictions"]):
        raise ValueError("leakage")


def tables(r,s):
    settings = r["settings"]
    assert r["version"]==VERSION and r["scenario"]==s.fingerprint
    base = dict(episode=r["id"],scenario=r["events"][0]["scenario_id"],fingerprint=r["scenario"],
                version=VERSION,policy=settings["policy"],mode=settings["mode"])
    rows = {k:[] for k in FIELDS}
    def append(k,**row):
        rows[k].append(dict(**base,ordinal=len(rows[k]),**row))
    m = r["metrics"]
    append("episode",status=r["status"],start=r["start"],end=r["end"],completed=m["completed"],
           unfinished=m["unfinished"],weighted=m["weighted"],initial=r["initial"],final=r["final"],
           stochastic=settings["stochastic"],seed=settings["seed"],events=len(r["events"]))
    from app.domain.disruptions import Disruption
    known = {d.id:d for d in s.disruptions}
    known.update({d["id"]:Disruption.model_validate(d) for d in settings["unexpected"]})
    kinds = {k.id:k.kind for k in s.resources}
    trains = {t.id:t for t in s.trains}
    seen = set()
    for u in r["uses"]:
        tid,key = u["train"],u["key"]
        assert tid in trains and u["end"]>=u["start"]
        kind = kinds[key]
        fields = dict(train=tid,key=key,start=u["start"],end=u["end"],censored=u["censored"])
        append("occupation",kind=kind,**fields)
        if kind in ("platform","loop"):
            append("station",index=u["index"],**fields)
        if kind=="block":
            obs = u["obs"]
            if not obs:
                raise ValueError("missing original observation")
            identity = tid,obs["index"]
            assert identity not in seen
            seen.add(identity)
            end = None if u["censored"] else u["end"]
            due = trains[tid].stops[obs["index"]+1].arrival
            row = dict(train=tid,key=key,**obs,censored=u["censored"],target_exit=end,target_arrival=end,
                       target_runtime=None if end is None else end-obs["at"],
                       target_delay=None if end is None else max(0,end-due))
            validate_row(row,known)
            append("movement",**row)
    for d in r["decisions"]:
        append("decision",time=d["time"],train=d["train"],request=d["request"],index=d["index"],
               state=d["state"],ready=d["ready"],selected=d["selected"],blocked=encode(d["blocked"]).decode())
    return rows


class Sink:
    def __init__(self):
        self.ids = set()
        self.pending = defaultdict(list)
        self.hashes = {}
        self.files = {k:pq.ParquetWriter(ROOT/(k+".parquet.tmp"),schema,compression="zstd")
                      for k,schema in SCHEMA.items()}

    def add(self,r,s):
        if r["id"] in self.ids:
            raise ValueError("duplicate episode")
        self.ids.add(r["id"])
        rows = tables(r,s)
        self.hashes[r["id"]] = digest(rows)
        for k,v in rows.items():
            self.pending[k].extend(v)
            if len(self.pending[k])>=20000:
                self.flush(k)

    def flush(self,k):
        batch = pa.Table.from_pylist(self.pending[k],schema=SCHEMA[k])
        assert all(not batch.column(f.name).null_count for f in SCHEMA[k] if not f.nullable)
        self.files[k].write_table(batch)
        self.pending[k].clear()

    def finish(self):
        result = {}
        for k,f in self.files.items():
            self.flush(k)
            f.close()
            path = ROOT/(k+".parquet")
            path.with_suffix(".parquet.tmp").replace(path)
            reader = pq.ParquetFile(path)
            assert reader.schema_arrow.equals(SCHEMA[k])
            n = sum(b.num_rows for b in reader.iter_batches(columns=["ordinal"]))
            assert n==reader.metadata.num_rows
            result[k]=n
        save(ROOT/"dataset_manifest.json",dict(counts=result,row_hashes=self.hashes,version=VERSION))
        save(ROOT/"dataset_schema.json",{k:[dict(name=f.name,type=str(f.type),nullable=f.nullable)
             for f in schema] for k,schema in SCHEMA.items()})
        return result
