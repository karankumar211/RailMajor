import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import scenarios
from app.database.models import ScenarioRecord, ScenarioItem, User, Recommendation, ControllerDecision, Conflict
from app.data.synthetic_generator import Configuration, generate_scenario

API = "/api/v1/scenarios"


def test_round_trip_and_isolation(controller_headers, db):
    with TestClient(app, headers=controller_headers) as client:
        first = client.post(API, json={"family": "compound"}).json()
        second = client.post(API, json={"seed": 77}).json()
        a, b = (item["scenario_id"] for item in (first, second))
        assert a != b and len(client.get(API).json()) == 2
        for category in ("trains", "timetables", "movements", "disruptions"):
            left = client.get(f"{API}/{a}/records/{category}").json()
            right = client.get(f"{API}/{b}/records/{category}").json()
            assert left and all(x["scenario_id"] == a for x in left)
            assert all(x["scenario_id"] == b for x in right)
            if category == "disruptions":
                assert not right
            else:
                assert right
        assert scenarios.items(db, a, "timetables")[0]["data"] != scenarios.items(db, b, "timetables")[0]["data"]
        for category in ("conflicts", "recommendations"):
            db.add(ScenarioItem(scenario_id=a, category=category, item_id="one", payload={"test": True}))
            db.commit()
            assert scenarios.items(db, a, category)
            assert not scenarios.items(db, b, category)
        assert client.get(f"/api/v1/section/{a}/state").status_code == 404
        assert client.get("/api/v1/audit/decisions", params={"scenario_id": a}).status_code == 404
        assert client.get("/api/v1/section/default/state", headers={"X-Scenario-ID": b}).status_code == 404
        assert client.post("/api/v1/recommendations/x/decision",
                           json={"scenario_id": a, "decision_type": "ACCEPT"}).status_code == 404
        assert client.get(API + "/missing").status_code == 404
        assert client.get(API + "/legacy").status_code == 404
        exported = client.get(f"{API}/{a}/export").json()
        assert exported["fingerprint"] == first["fingerprint"]
        copy = client.post(API + "/import", json=exported)
        assert copy.status_code == 200
        c = copy.json()["scenario_id"]
        assert c != a and client.get(f"{API}/{c}").json() == exported
        assert client.post(API, json={"scenario_id": a}).status_code == 409
        assert client.get(f"{API}/{a}").json() == exported
        for field, value in (("schema_version", "99"), ("generator_version", "none")):
            bad = dict(exported, scenario=dict(exported["scenario"], **{field: value}))
            assert client.post(API + "/import", json=bad).status_code == 422
        assert client.post(API + "/import", json=dict(exported, fingerprint="0"*64)).status_code == 422
        missing = dict(exported["scenario"])
        del missing["schema_version"]
        assert client.post(API + "/import", json=dict(exported, scenario=missing)).status_code == 422
        exported["scenario"]["trains"][1]["id"] = exported["scenario"]["trains"][0]["id"]
        assert client.post(API + "/import", json=exported).status_code == 422
        assert len(client.get(API).json()) == 3
        assert db.query(User).count() == 1
        for model in (Recommendation, ControllerDecision, Conflict):
            assert db.query(model).count() == 0


def test_failed_write_rolls_back(db, monkeypatch):
    def fail(scenario):
        yield "trains", "t", {}
        raise RuntimeError("injected failure")
    monkeypatch.setattr(scenarios, "projections", fail)
    with pytest.raises(RuntimeError, match="injected"):
        scenarios.store(db, generate_scenario(Configuration()))
    assert not scenarios.catalog(db)
    assert db.query(ScenarioItem).count() == 0


def test_unauthorized_and_bad_config(controller_headers):
    with TestClient(app) as client:
        for path in ("", "/x", "/x/export", "/x/records/trains"):
            assert client.get(API + path).status_code == 401
        assert client.post(API + "/import", json={}).status_code == 401
        for body in ({"family": "unknown"}, {"horizon": 1}, {"seed": True}, {"extra": 1}):
            assert client.post(API, headers=controller_headers, json=body).status_code == 422
