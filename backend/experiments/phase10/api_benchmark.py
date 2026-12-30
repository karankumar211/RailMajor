"""Explicit pytest-only measurement using conftest's disposable database."""
from fastapi.testclient import TestClient
from app.database.scenarios import store
from app.services.twin import repository
from prediction.api import app
from .profile import timing,input_case
from .generate import ROOT,save


def test_api_timing(db,controller_headers):
    s,state,h,tid,i,policy = input_case()
    key = state.scenario_id
    store(db,s,key)
    for e in h:
        repository.accept(db,key,e)
    body = dict(version=state.state_version,snapshot=state.snapshot_fingerprint,
                item=dict(train=tid,index=i,policy=policy,task="runtime"))
    with TestClient(app,headers=controller_headers) as client:
        def call():
            r = client.post(f"/api/v1/scenarios/{key}/prediction/eta",json=body)
            assert r.status_code==200 and r.json()["predictions"][0]["status"] in ("ML","WARNINGS")
        call()
        results = timing(call,100)
    assert repository.current(db,key)==state
    save(ROOT/"api_latency.json",results)
