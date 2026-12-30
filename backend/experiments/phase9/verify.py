"""Offline integrity check. Verify the original and corrected manifests separately."""
from .runner import (ROOT,JOBS,STRESS,MATCH,REPEAT,SCALE,Settings,save,sha,digest,json,path,
                     manifest,context,one,encode,read,gzip)
from .correction import verify,corrected_source,FIX
from .dataset import tables,SCHEMA
import pyarrow.parquet as pq
import pyarrow.compute as pc
import pyarrow as pa


def replay_rows():
    # A separate reconstruction of the observation tables from repeated simulations.
    out = {}
    for seed in REPEAT:
        a = context(seed)
        r = one(a,Settings(seed=700000+seed,policy="EDD",stochastic=True))
        out[r["id"]] = dict(source=r["fingerprint"],rows=digest(tables(r,a[0])))
    save(ROOT/"repeat_rows.json",out)


def check():
    uid = verify()
    assert digest(corrected_source())==digest(json.loads((ROOT/"corrected_manifest.json").read_bytes()))
    hashes = json.loads((ROOT/"episode_checksums.json").read_bytes())
    for k,value in hashes.items():
        assert sha((ROOT/k).read_bytes())==value
    assert len(hashes)==len(JOBS)+len(MATCH)
    rows = json.loads((ROOT/"dataset_manifest.json").read_bytes())
    repeat = json.loads((ROOT/"repeat_rows.json").read_bytes())
    assert len(repeat)==60
    assert all(rows["row_hashes"][k]==v["rows"] for k,v in repeat.items())
    admission = pq.read_table(ROOT/"episode.parquet")
    ids = admission["episode"].combine_chunks()
    assert len(set(ids.to_pylist()))==len(ids)==1390
    assert set(ids.to_pylist())==set(rows["row_hashes"])
    for k,sch in SCHEMA.items():
        f = pq.ParquetFile(ROOT/(k+".parquet"))
        assert f.schema_arrow.equals(sch)
        assert rows["counts"][k]==f.metadata.num_rows
        for batch in f.iter_batches():
            assert all(not batch[i].null_count for i,field in enumerate(sch) if not field.nullable)
            assert pc.all(pc.is_in(batch.column("episode"),value_set=ids)).as_py()
            if k=="movement":
                assert pc.all(pc.equal(batch.column("available"),batch.column("at"))).as_py()
                for x in sch.names:
                    if x.startswith("target_"):
                        assert pc.all(pc.equal(pc.is_null(batch.column(x)),batch.column("censored"))).as_py()
                assert not pc.any(pc.less_equal(batch.column("target_exit"),batch.column("at"))).as_py()
    print("validated",rows["counts"],"independent dataset repeats",len(repeat),"checked",len(hashes),"checkpoints")
    print("pending",sum(not path(*j).exists() for j in JOBS))
    save(ROOT/"simulation_configuration.json",dict(version=manifest()["version"],settings=Settings.model_json_schema(),
        design="stress = jitter, CP = known vs revealed closures without jitter, scale = deterministic",
        correction="hold resume, terminal state guard",source=manifest()["source"]))
    save(ROOT/"seed_partitions.json",dict(phase8=json.loads((ROOT.parent/"phase8/seed_partitions.json").read_bytes()),
        stress=STRESS,matched=MATCH,repeat=REPEAT,uncertainty_offset=700000,scale=SCALE))
    save(ROOT/"artifact_checksums.json",{p.relative_to(ROOT).as_posix():sha(p.read_bytes())
         for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name!="artifact_checksums.json"})


if __name__=="__main__":
    import sys
    if "--repeat" in sys.argv:
        replay_rows()
    else:
        check()
