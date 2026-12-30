"""Run from backend. Only a verified private backup with an empty WAL is accepted."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from secrets import token_hex
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).parent


def migrate(path):
    env = dict(os.environ,DATABASE_URL="sqlite:///"+path.as_posix())
    for opts in ([],["-c","audit.ini"]):
        subprocess.run([sys.executable,"-m","alembic",*opts,"upgrade","head"],env=env,check=True)


def inventory(path):
    result = {}
    with closing(sqlite3.connect(path)) as db:
        version = db.execute("select version_num from alembic_version").fetchone()[0]
        assert db.execute("pragma integrity_check").fetchone()==("ok",)
        for name, in db.execute("select name from sqlite_master where type='table'"):
            if name=="alembic_version" or name.startswith("sqlite_"):
                continue
            table = name.replace('"','""')
            rows = sorted(hashlib.sha256(repr(row).encode()).digest()
                          for row in db.execute(f'SELECT * FROM "{table}"'))
            result[name] = len(rows),hashlib.sha256(b"".join(rows)).digest()
    return version,result


def preservation(root,source):
    if source.name!="railopt.db" or "backup" not in source.parent.parent.name or Path(str(source)+"-wal").stat().st_size:
        raise ValueError("Expected offline private backup with empty WAL")
    copy = root/"legacy.sqlite"
    shutil.copyfile(source,copy)
    v,before = inventory(copy)
    migrate(copy)
    head,after = inventory(copy)
    with closing(sqlite3.connect(copy)) as db:
        audit = db.execute("select version_num from decision_revision").fetchone()[0]
    assert head=="p3_001" and audit=="p15_001" and all(after[k]==x for k,x in before.items())
    return dict(previous=v,head=head,audit=audit,tables=len(before),rows=sum(n for n,_ in before.values()),matched=True)


def measure(path):
    from app.database.db import SessionLocal,engine
    from decision_audit import ledger as log,service
    from experiments.optimization_exact import simple
    from maintenance.planner import schedule
    assert Path(engine.url.database).resolve()==path.resolve()
    args = simple(n=2)
    best,_ = schedule(args,2.)
    plan,report,src = best
    ctx = service.capture(args)
    option = dict(id=report.validation_id,plan=plan.model_dump(mode="json"),source=src)
    presented = dict(options=[option])
    evidence = report.model_dump(mode="json")
    snapshot = args[1].snapshot_fingerprint

    def write(i):
        start = perf_counter()
        with SessionLocal() as db, log.transaction(db):
            event = log.append(db,"synthetic",str(i),log.digest(i),"displayed",
                args[1].scenario_id,snapshot,presented,evidence,context=ctx,maintenance=False)
        return event.sequence,(perf_counter()-start)*1000

    def point(n):
        with SessionLocal() as db:
            start = perf_counter()
            check = log.verify(db)
            elapsed = (perf_counter()-start)*1000
            assert check["valid"] and check["sequence"]==n
            size = db.connection().exec_driver_sql("pragma page_count").scalar()
            size *= db.connection().exec_driver_sql("pragma page_size").scalar()
            replay = []
            for i in (1,n//2,n) if n else ():
                start = perf_counter()
                result = service.historical(db,i)
                replay.append((perf_counter()-start)*1000)
                assert result["snapshot"]["snapshot_fingerprint"]==snapshot
            return dict(n=n,verify_ms=elapsed,bytes=size,replay_ms=replay)

    points = [point(0)]
    times = []
    for i in range(1000):
        n,ms = write(i)
        assert n==i+1
        times.append(ms)
        if n%100==0:
            points.append(point(n))
    start = perf_counter()
    with ThreadPoolExecutor(4) as pool:
        parallel = list(pool.map(write,list(range(1000,1200))*2))
    seconds = perf_counter()-start
    assert len(set(k for k,_ in parallel))==200
    points.append(point(1200))
    engine.dispose()
    return dict(points=points,append_ms=times,parallel_ms=[ms for _,ms in parallel],
                workers=4,parallel_seconds=seconds,parallel_unique=200)


if __name__=="__main__":
    with TemporaryDirectory(prefix="railopt-audit-") as work:
        root = Path(work)
        path = root/"trial.sqlite"
        os.environ.update(ENVIRONMENT="testing",ENABLE_DEMO="false",JWT_SECRET=token_hex(32),
                          DATABASE_URL="sqlite:///"+path.as_posix())
        result = preservation(root,Path(sys.argv[1]).resolve())
        migrate(path)
        data = measure(path)
        data["preservation"] = result
        (ROOT/"results.json").write_text(json.dumps(data,indent=2)+"\n",encoding="ascii")
        print(result,data["points"][-1])

