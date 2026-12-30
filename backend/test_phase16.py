"""Gateway regression on the temporary conftest database, never the demo file."""
import pytest
from fastapi.testclient import TestClient
from alembic.config import Config
from alembic import command
from console16.gateway import app,initialize
from app.services.twin import repository

API = "/api/v1/"
KEY = "graph-27006"


@pytest.mark.parametrize("path",["console/catalog","console/research","console/"+KEY,
    "graph-learning/models","rl/models","prediction/models","simulation/configurations",
    "audit/history","optimization/configurations","scenarios/"+KEY+"/twin/state"])
def test_gateway_requires_auth(path):
    assert TestClient(app).get(API+path).status_code==401


@pytest.fixture
def client(db,controller_headers):
    cfg = Config("audit.ini")
    cfg.attributes["engine"] = db.get_bind()
    command.upgrade(cfg,"head")
    initialize(db)
    db.rollback()
    return TestClient(app,headers=controller_headers)


def test_integrated_snapshot(client,db):
    before = repository.current(db,KEY)
    view = client.get(API+"console/"+KEY).json()
    assert view["snapshot"]==before.snapshot_fingerprint and view["conflicts"] and view["entries"]
    query = dict(version=before.state_version,snapshot=view["snapshot"],policy="STATIC",
                 kind="weather",block="BLK_GZB_ALJN_DN",start=1800,duration=900)
    url = API+"console/"+KEY+"/trial"
    assert client.post(url,json=dict(query,version=1)).status_code==409
    assert client.post(url,json=dict(query,block="bogus")).status_code==422
    result = client.post(url,json=query).json()
    assert [x["policy"] for x in result]==["STATIC","EDD"]
    assert all(x["events"] and x["metrics"]["completed"] for x in result)
    initialize(db)
    assert repository.current(db,KEY)==before


def test_gateway_research(client):
    data=client.get(API+"console/research").json()
    assert len(data["charts"])>=9 and all(c["values"] for c in data["charts"])
    scope = client.get(API+"console/graph-27000").json()
    for route in ("graph-learning/precedence","rl/proposal"):
        resp=client.post(API+"scenarios/graph-27000/"+route,json=dict(version=1,snapshot=scope["snapshot"]))
        assert resp.status_code==200 and resp.json()["advisory"],resp.text[:120]


def test_audited_failure(client,monkeypatch):
    import hybrid.engine as engine
    key = "graph-27000"
    scope=client.get(API+"console/"+key).json()
    url=API+"audit/scenarios/"+key+"/display"
    headers={"Idempotency-Key":"stale"}
    assert client.post(url,json=dict(version=2,snapshot=scope["snapshot"]),headers=headers).status_code==409
    original = engine.gate
    def reject(*args):
        report,_ = original(*args)
        return report,"INVALID"
    monkeypatch.setattr(engine,"gate",reject)
    r=client.post(url,json=dict(version=1,snapshot=scope["snapshot"],learned=False),
                  headers={"Idempotency-Key":"fail"})
    assert r.status_code==422 and r.json()["kind"]=="validation_failure"
    assert not r.json()["presented"]["options"]
    assert client.get(API+"audit/verify").json()["sequence"]==2

