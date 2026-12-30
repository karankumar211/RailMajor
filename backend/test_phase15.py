import csv
import io
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from fastapi.testclient import TestClient

from app.database.db import SessionLocal
from app.database.scenarios import store
from app.domain.events import Event
from app.services.twin import repository
from experiments.phase14.study import inputs,A
from decision_audit import ledger as log
from decision_audit.api import app,base


@pytest.fixture(autouse=True)
def audit_schema(dataset):
    from alembic import command
    from alembic.config import Config
    with SessionLocal() as session:
        config = Config("audit.ini")
        config.attributes["engine"] = session.get_bind()
        command.upgrade(config,"head")


def add(i):
    with SessionLocal() as db, log.transaction(db):
        return log.append(db,"benchmark",str(i),str(i),"displayed","case","0"*64,{},{})


def test_concurrent_idempotence(db):
    with ThreadPoolExecutor(6) as pool:
        items = list(pool.map(add,list(range(50))*2))
    assert len(set(items)) == 50
    assert log.verify(db)["sequence"] == 50 and log.verify(db)["valid"]


def test_rollback(db):
    with pytest.raises(RuntimeError), log.transaction(db):
        log.append(db,"a","b","c","accepted","d","e",{}, {})
        raise RuntimeError
    assert not list(log.rows(db))


@pytest.mark.parametrize("sql",["UPDATE decision_events SET body='x'", "DELETE FROM decision_events",
    "INSERT OR REPLACE INTO decision_events SELECT * FROM decision_events"])
def test_guards(db,sql):
    add(1)
    with pytest.raises(IntegrityError):
        db.execute(text(sql))
    db.rollback()
    assert log.verify(db)["valid"]


@pytest.mark.parametrize("attack",["UPDATE decision_events SET body='{}' WHERE sequence=2",
    "DELETE FROM decision_events WHERE sequence=2","DELETE FROM decision_events WHERE sequence=3",
    "UPDATE decision_events SET sequence=4 WHERE sequence=2",
    "INSERT INTO decision_events VALUES(4,'extra','{}','x','y')"])
def test_tamper(db,attack,tmp_path,monkeypatch):
    for n in range(3):
        add(n)
    checkpoint = tmp_path/"trusted.json"
    checkpoint.write_text(json.dumps(log.verify(db)))
    monkeypatch.setenv("RAILOPT_AUDIT_CHECKPOINT",str(checkpoint))
    assert log.verify(db)["anchored"]
    for name in ("audit_next","audit_no_update","audit_no_delete"):
        db.execute(text("DROP TRIGGER "+name))
    db.execute(text(attack))
    db.commit()
    assert not log.verify(db)["valid"]


@pytest.fixture
def case(db,controller_headers):
    s,st,h,p=inputs(26004)
    store(db,s,st.scenario_id)
    for event in h:
        repository.accept(db,st.scenario_id,event)
    with TestClient(app,headers=controller_headers) as client:
        yield client,st


def post(c,path,token,body):
    return c.post(base+path,json=body,headers={"Idempotency-Key":token})


def show(c,st,work=False):
    q=dict(version=1,snapshot=st.snapshot_fingerprint)
    if work:
        q["program"]=dict(requests=[dict(id="job",resource=A,earliest=1200,latest=18000,
                             duration=1800,priority=3,fixed_start=3600)])
    else:
        q["learned"]=False
    path=f"/scenarios/{st.scenario_id}/display"
    r=post(c,path,"show",q)
    assert r.status_code==200,r.text[:300]
    assert r.json()==post(c,path,"show",q).json()
    return r.json()["presented"]["options"][0]


def test_auth():
    with TestClient(app) as c:
        for path in ("verify","history","export/csv","checkpoint","replay/1"):
            assert c.get(base+"/"+path).status_code==401
        assert post(c,"/decisions","x",{}).status_code==401


def test_decisions(case,db):
    c,st=case
    o=show(c,st)
    q=dict(action="accepted",selected=o["id"],display=1)
    path="/decisions"
    assert post(c,path,"bad",dict(q,controller="forged")).status_code==422
    assert post(c,path,"bad",dict(q,verdict="VALID")).status_code==422
    r=post(c,path,"one",q)
    assert r.status_code==200,r.text[:300]
    assert r.json()==post(c,path,"one",q).json()
    assert post(c,path,"one",dict(q,action="rejected")).status_code==409
    assert post(c,path,"two",dict(q,action="rejected")).json()["kind"]=="rejected"
    changed=dict(q,action="modified",plan=dict(o["plan"],objectives=[dict(name="fake",value=-999)]))
    assert post(c,path,"three",changed).status_code==422
    changed["reason"]="Controller review"
    r=post(c,path,"three",changed)
    assert r.status_code==200,r.text[:400]
    assert r.json()["validation"]["report"]["metrics"]["weighted_delay"]==o["weighted"]
    changed["plan"]["trains"] = changed["plan"]["trains"][:-1]
    r=post(c,path,"four",changed)
    assert r.status_code==422 and r.json()["kind"]=="validation_failure"
    repository.accept(db,st.scenario_id,Event(scenario_id=st.scenario_id,event_id="clock",expected_version=1,
                              time=st.simulation_time+1,kind="advance"))
    assert post(c,path,"five",q).json()["kind"]=="stale_rejection"
    assert c.get(base+"/replay/2").json()["snapshot"]["snapshot_fingerprint"]==st.snapshot_fingerprint
    assert c.get(base+"/history?limit=2").json()["next_after"]==2
    assert c.get(base+"/history?after=2").json()["events"][0]["sequence"]==3
    exported=c.get(base+"/export/json").json()
    assert len(exported)==6 and exported[0]["presented"]["options"][0]==o
    original_limit = csv.field_size_limit(32*1024*1024)
    try:
        rows=list(csv.DictReader(io.StringIO(c.get(base+"/export/csv").text)))
    finally:
        csv.field_size_limit(original_limit)
    assert json.loads(rows[1]["body"])["selected"]==o["id"]
    assert c.get(base+"/verify").json()["valid"]


def test_maintenance_restart(case,db):
    c,st=case
    o=show(c,st,True)
    q=dict(action="maintenance_reviewed",display=1,selected=o["id"])
    assert post(c,"/decisions","invalid",dict(q,action="accepted")).status_code==422
    r=post(c,"/decisions","review",q)
    assert r.status_code==200,r.text[:300]
    env=dict(os.environ,DATABASE_URL=str(db.get_bind().url))
    subprocess.run([sys.executable,"-c",
        "from app.database.db import SessionLocal; from decision_audit.service import historical; "
        "r=historical(SessionLocal(),2); assert r['event']['presented']['options'][0]['windows'][0]['duration']==1800 "
        "and r['event']['kind']=='maintenance_reviewed'"],env=env,check=True)




def test_checkpoint_missing(db,tmp_path,monkeypatch):
    monkeypatch.setenv("RAILOPT_AUDIT_CHECKPOINT",str(tmp_path/"missing"))
    with pytest.raises(log.Conflict):
        log.verify(db)


def test_checkpoint_prefix(db):
    first = add(1)
    add(2)
    assert log.verify(db,(1,first.current))["valid"]
    assert log.verify(db,(1,"0"*64))["errors"] == [[1,"checkpoint"]]


def test_stale_display(case):
    c,st = case
    r=post(c,f"/scenarios/{st.scenario_id}/display","stale",dict(version=2,snapshot=st.snapshot_fingerprint))
    assert r.status_code==409 and r.json()["kind"]=="stale_rejection"
    assert c.get(base+"/checkpoint").json()["current"]==r.json()["current"]


def test_missing_guard(db):
    db.execute(text("DROP TRIGGER audit_no_update"))
    db.commit()
    with pytest.raises(log.Conflict):
        add(1)
