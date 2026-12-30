"""Re-run both replanning arms. Preserve original results for full traceability."""
from concurrent.futures import ProcessPoolExecutor
from .runner import (ROOT,MATCH,manifest,digest,encode,save,read,json,designs,one,gzip,
                     sha,Path)

FIX = ROOT/"replanned"


def corrected_source():
    m = manifest()
    if m["source"]["service.py"]!="77111c283cd1c37a4612f07c38771261d7c859472277006ef17e4b13293fb636":
        raise ValueError("unexpected post-study service change")
    saved = ROOT/"service-holdfix.txt"
    assert saved.read_text().replace('            if self.cfg.mode=="online":',
        '            if all(pos.lifecycle=="COMPLETED" for pos in self.state.positions):\n'
        '                self.execution_check = "HISTORICAL_COMPLETION"\n'
        '                return "COMPLETED",None\n            if self.cfg.mode=="online":')==(ROOT/"service-study.txt").read_text()
    m["source"]["service.py"] = sha(saved.read_bytes())
    return m


def verify():
    m = corrected_source()
    old = json.loads((ROOT/"experiment_manifest.json").read_bytes())
    original = (ROOT/"service-precorrection.txt").read_text()
    assert original.replace("h.start>=self.now and pos.holding_since is None",
                            "h.start>=self.now and h.start!=pos.holding_since")==(ROOT/"service-holdfix.txt").read_text()
    assert old["source"]["service.py"]==sha((ROOT/"service-precorrection.txt").read_bytes())
    m["source"]["service.py"] = old["source"]["service.py"]
    assert digest(m)==digest(old)
    return digest(old)


def fixed(seed):
    target = FIX/f"{seed}.json.gz"
    uid = digest(corrected_source())
    if target.exists():
        data = json.loads(gzip.decompress(target.read_bytes()))
        assert data["uid"]==uid and data["seed"]==seed
        return
    rows = []
    for a,cfg in designs("cp",seed):
        if cfg.mode=="replan":
            r = one(a,cfg)
            if seed==MATCH[0]:
                other = one(a,cfg)
                r["repeat"] = {k:r[k]==other[k] for k in ("initial","scenario","settings","events","uses",
                              "decisions","final","status","metrics","fingerprint")}
                r["repeat_id"] = other["fingerprint"]
            rows.append(r)
    save(target,gzip.compress(encode(dict(seed=seed,uid=uid,rows=rows)),compresslevel=1,mtime=0),True)


def corrected(job,uid,new):
    record = read(*job,uid)
    if job[0]=="cp":
        update = json.loads(gzip.decompress((FIX/f"{job[1]}.json.gz").read_bytes()))
        assert update["uid"]==new and update["seed"]==job[1]
        for i,r in zip((2,5),update["rows"],strict=True):
            assert record["rows"][i]["id"]==r["id"]
            record["rows"][i]=r
    return record


if __name__=="__main__":
    verify()
    save(ROOT/"corrected_manifest.json",corrected_source())
    with ProcessPoolExecutor(2) as pool:
        for i,_ in enumerate(pool.map(fixed,MATCH),1):
            if not i%5:
                print("replanned",i,flush=True)
