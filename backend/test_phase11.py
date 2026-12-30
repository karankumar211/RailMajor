import gzip,json,copy
from pathlib import Path
from hashlib import sha256
import pytest
from fastapi.testclient import TestClient
from app.database.scenarios import store
from app.services.twin import repository
from experiments.phase11.teacher import inputs,ROOT,build
from experiments.optimization_exact import simple
from graph_learning.api import app,slots
from graph_learning.models import t,Batch,Net,norm,tensors
from graph_learning import service
from graph_learning.cycles import cycles

@pytest.fixture
def g():
    return build(*inputs(34002))

def read(name):
    return json.loads((ROOT/(name+".json")).read_bytes())

def test_order_identity(g):
    s,st,e,p=inputs(34002)
    assert g==build(s,st,e,p)
    assert g["edges"]==sorted(g["edges"]) and g["trains"]==sorted(g["trains"])
    assert set(g["resources"])=={r.id for r in s.resources}
    assert {x[0] for x in g["x"]}=={0,1}
    assert len({(i,j) for i,j,_ in g["edges"]})<len(g["edges"])
    assert len({a.block for a in s.arcs})<=len(g["resources"])

@pytest.mark.parametrize("n",[1,2,10,50])
def test_sizes(n):
    g=build(*simple(n=n,spacing=0))
    assert len(g["trains"])==n
    assert len(g["pairs"])==n*(n-1)
    if n==1: assert not service.infer(g,inputs(34002)[0].config)["predictions"]

def test_history():
    s,st,h,p=simple(n=3,stage=2)
    with pytest.raises(Exception): build(s,st,h[:-1],p)
    g=build(s,st,h,p)
    for pos in st.positions:
        if pos.lifecycle=="RUNNING":
            assert all((g["trains"][i],k)!=(pos.train_id,pos.stop_index)
                for q in g["pairs"] for i,k in zip(q["key"][:2],q["key"][3:]))

def test_no_leak(g):
    assert not set(g)&{"seed","family","labels","cost","objective","future"}
    other=copy.deepcopy(g)
    other.update(labels=[123],objective=123,seed=123)
    for k,v in tensors(g):
        assert t.equal(v,tensors(other)[k])
    assert not g["eta_available"]

def test_isolation():
    meta=read("formal")
    assert len(meta)==len({r["operational"] for r in meta})==len({r["seed"] for r in meta})
    assert not {r["operational"] for r in meta}&{r["operational"] for r in json.loads((ROOT.parent/"phase10/scenario_manifest.json").read_text())}
    for r in meta:
        assert r["seed"]<50000
        if r["labels"]:
            assert r["verdict"]=="VALID" and r["native"] in ("OPTIMAL","FEASIBLE")

def test_labels():
    for f in (ROOT/"pilot").glob("*.gz"):
        r=json.loads(gzip.decompress(f.read_bytes()))
        for y,a,b,c,d in r["labels"]:
            assert (y==1 and a<b<=c<d) or (y==0 and c<d<=a<b)
    for r in read("ambiguity_analysis"):
        if r["native"]=="UNKNOWN": assert r["comparable"] is None

@pytest.mark.parametrize("name",["linear","MLP","GCN","GAT","SAGE","typed"])
def test_antisymmetric(name,g):
    t.set_num_threads(1)
    b=Batch.from_data_list([tensors(g),tensors(build(*simple(n=3)))])
    stats=norm(b)
    m=Net(name,stats).eval()
    z=m(b)
    z.sum().backward()
    assert all(t.isfinite(p.grad).all() for p in m.parameters() if p.requires_grad)
    b.pair_index=b.pair_index[[1,0,2]]
    b.z=b.z[:,[1,0,3,2,4,5,6]]
    t.testing.assert_close(z,-m(b))
    t.testing.assert_close(z.sigmoid()+m(b).sigmoid(),t.ones_like(z))

def test_cycles():
    g=dict(pairs=[dict(key=[i,(i+1)%3]) for i in range(3)])
    assert cycles(g,[.8]*3)==[[0,1,2]]
    assert not cycles(g,[.8,.8,.2])

def test_registry(g):
    original=copy.deepcopy(g)
    result=service.infer(g,inputs(34002)[0].config)
    service.load.cache_clear()
    assert result["predictions"]==service.infer(g,inputs(34002)[0].config)["predictions"]
    assert original==g and not result["validated"] and result["model"]
    assert all(0<=q["score"]<=1 for q in result["predictions"])

def test_integrity(monkeypatch,g):
    service.load.cache_clear()
    monkeypatch.setattr(service,"PIN","bad")
    assert all(r["fallback"]=="EDD" for r in service.infer(g,inputs(34002)[0].config)["predictions"])

def test_missing(g):
    g["x"][0][11]=0
    assert service.infer(g,inputs(34002)[0].config)["diagnostic"]=="missing length"
    assert service.infer(dict(g,horizon=1),inputs(34002)[0].config)["diagnostic"]=="out of scope"

def test_controller(db,controller_headers):
    s,st,h,_=inputs(34002)
    key=st.scenario_id
    store(db,s,key)
    for e in h: repository.accept(db,key,e)
    url=f"/api/v1/scenarios/{key}/graph-learning/"
    body=dict(version=1,snapshot=st.snapshot_fingerprint)
    with TestClient(app) as client:
        assert client.post(url+"graph",json=body).status_code==401
        client.headers.update(controller_headers)
        assert client.get("/api/v1/graph-learning/models").status_code==200
        assert client.post(url+"graph",json=body).json()["pairs"]==build(*inputs(34002))["pairs"]
        assert client.post(url+"precedence",json=body).json()["predictions"]
        assert client.post(url+"precedence",json=dict(body,version=2)).status_code==409
        assert client.post(url+"graph",json=dict(body,horizon=0)).status_code==422
        assert client.post(url+"graph",json=dict(body,path="bad")).status_code==422
        with slots,slots:
            assert client.post(url+"graph",json=body).status_code==429
    assert repository.current(db,key)==st

def test_preservation():
    for name in ("phase10",):
        root=ROOT.parent/name
        for path,h in json.loads((root/"artifact_checksums.json").read_bytes()).items():
            assert sha256((root/path).read_bytes()).hexdigest()==h



def test_ood():
    a=inputs(34002,True)
    assert service.infer(build(*a),a[0].config)["diagnostic"]=="out of scope"

def test_offline_parity(g):
    row=json.loads(gzip.decompress((ROOT/"pilot/34002.json.gz").read_bytes()))
    assert g==row["graph"]

def test_calibration():
    r=read("selection")
    assert all(v>0 for v in r["temperatures"].values())
    assert r["threshold"]==.6
    assert read("calibration_results")["curve"]["0.6"][0]<1

def test_train_stats():
    from experiments.phase11.train import prep,load
    data=Batch.from_data_list(prep(load("train")))
    m,_=service.load()
    t.testing.assert_close(data.x.mean(0),m.mu)
    t.testing.assert_close(data.z.mean(0),m.zm)
