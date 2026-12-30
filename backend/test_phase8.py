"""Offline research controls. Never invoke the formal search in regression tests."""
from itertools import combinations
from xml.etree import ElementTree
import pytest
from experiments.phase8 import runner as run
from experiments.phase8.analysis import views, checksums
from experiments.phase8.core import ROOT, encode, sha, save, trial, assess, case, digest
from experiments.phase8.stats import paired, holm, summary, track, fairness
from experiments.phase8.charts import layout, svg, distribution
from experiments.optimization_exact import simple, order_cost


def test_seed_partitions():
    for (a,b),(c,d) in combinations(run.PARTITIONS.values(),2):
        assert b<c or d<a
    assert len(set(run.IDS))==len(run.IDS)==690
    assert max(run.IDS)<50000


def test_semantic_seed_independence():
    s = case(24000)[0]
    other = s.model_copy(update={"config":s.config.model_copy(update={"seed":24001})})
    assert run.axes(s)==run.axes(other)
    assert run.axes(s)!=run.axes(case(24006)[0])


def test_history_and_state():
    for i,kind in [(24042,"COMPLETED"),(24048,"RUNNING")]:
        a = case(i)
        assert any(x.lifecycle==kind for x in a[1].positions)
        assert len(a[2])==a[1].state_version


def test_frozen_identity(monkeypatch):
    m = run.load(ROOT/"experiment_manifest.json")
    monkeypatch.setattr(run,"context",lambda:m["environment"])
    assert run.verify()==m["id"]
    assert digest(run.FROZEN)==m["configuration"]
    assert run.SUB==run.FROZEN["subset"]


def test_changed_budget_rejected(monkeypatch):
    monkeypatch.setitem(run.FROZEN,"det",1.)
    with pytest.raises(ValueError):
        run.verify()


def test_earlier_results():
    for file,key in run.load(ROOT/"experiment_manifest.json")["historical"].items():
        assert sha((ROOT.parent/file).read_bytes())==key


def test_all_references():
    rows = run.load(ROOT/"model_equivalence.json")
    assert len(rows)==92
    assert all(r["match"] for r in rows)
    assert sum(r["native"]=="INFEASIBLE" for r in rows)==2


@pytest.mark.parametrize("spacing,gap",[(0,1),(2,4),(14,1)])
def test_independent_bounds(spacing,gap):
    a = simple(n=3,spacing=spacing,headway=gap)
    opt = order_cost(3,spacing,gap)
    r = trial(a,({}, {}, None),2,"COLD",3,2)
    assert r["exact"] and r["cost"]==opt
    assert 0<=r["individual"]<=r["lower"]<=opt
    if spacing==0:
        assert r["lower"]>0


def test_paired_complete_only():
    r = paired([(12,6),(4,5),(0,0),(None,1),(1,None)])
    assert (r["wins"],r["ties"],r["losses"],r["n"])==(1,1,1,3)
    assert r["zero"]==1 and r["pct"]==12.5 and r["median"]==0
    assert r["ratio"]==31.25 and r["difference"]==pytest.approx(5/3)


def test_zero_and_empty():
    r = paired([(0,0)])
    assert r["pct"] is None and r["ratio"] is None and r["p"]==1
    assert paired([(0,None)])==dict(n=0,p=None)
    assert summary([])["mean"] is None


def test_bootstrap():
    data = [(i,i//2) for i in range(50)]
    a,b = paired(data),paired(data)
    assert encode(a)==encode(b)
    assert a["ci"]["difference"][0]<a["difference"]<a["ci"]["difference"][1]


def test_holm():
    assert holm([.02,.5,.001,.015])==pytest.approx([.045,.5,.004,.045])


def test_denominator():
    rows = [dict(cost=None,native="UNKNOWN",verdict="NONE",fallback="EDD")]*2
    r = track(rows)
    assert (r["n"],r["available"],r["fallback"],r["cost"]["mean"])==(2,0,2,None)
    assert assess(simple(),None,None)["cost"] is None


def test_separate_views():
    x = dict(primary=dict(cost=None,fallback="EDD",system_seconds=1),reference={},cold={},prep=.1,
             base={"EDD":dict(cost=7,seconds=.2,times_ms=dict(construction=1,validation=1))},best="EDD")
    v = views(x)
    assert v["BEST"]["cost"] is None and v["System"]["cost"]==7
    assert v["System"]["seconds"]==1


def test_fairness_threshold():
    r = fairness([dict(trains=[["Freight",3600,14400],["Freight",3601,14401]])])
    assert r["Freight"]["delay"]["above3600"]==1
    assert r["Freight"]["holding"]["above14400"]==1


def test_atomic_interruption(monkeypatch,tmp_path):
    path = tmp_path/"a.json"
    save(path,1)
    def crash(*args):
        raise InterruptedError
    monkeypatch.setattr(run.os,"replace",crash)
    with pytest.raises(InterruptedError):
        save(path,2)
    assert run.load(path)==1


def test_resume_and_duplicate(monkeypatch,tmp_path):
    monkeypatch.setattr(run,"IDS",[0])
    monkeypatch.setattr(run,"verify",lambda:"id")
    monkeypatch.setattr(run,"job",lambda i:dict(value=i))
    (tmp_path/"lost.tmp").write_bytes(b"{")
    run.execute("id",0,tmp_path)
    before = (tmp_path/"0.json").read_bytes()
    run.main(tmp_path,1,False)
    assert (tmp_path/"0.json").read_bytes()==before
    assert run.checkpoint(tmp_path/"0.json","id",0)["value"]==0


def test_tampering(tmp_path):
    p = tmp_path/"test.json"
    save(p,dict(id="x",index=2,checksum=sha(encode(1)),data=2))
    with pytest.raises(ValueError):
        run.checkpoint(p,"x",2)


def test_chart_measurements():
    bins = distribution([0,1,5,10],[0,5,10])
    assert sum(bins.values())==4
    panel = layout(1,"a & b","units",bins)
    assert [x["value"] for x in panel["bars"]]==[2,2]
    ElementTree.fromstring(svg(panel))


def test_reproducible_statistics():
    xs = [dict(cost=None,native="UNKNOWN",verdict="NONE") for _ in range(4)]
    assert encode(track(xs))==encode(track(list(reversed(xs))))


def test_summary_integrity():
    assert run.load(ROOT/"artifact_checksums.json")==checksums()
    report = run.load(ROOT/"statistical_summary.json")
    charts = run.load(ROOT/"charts/source.json")
    assert len(charts)==16
    assert report["metrics"]["BEST"]["n"]==600
    for r in charts[0]["bars"]:
        assert r["value"]==report["metrics"][r["label"]]["cost"]["mean"]


def test_portable_records():
    from experiments.phase8.reaggregate import portable
    records = portable()
    assert len(records)==690
    for i in range(30000,30600):
        x = records[i]
        assert x["meta"]["config"]["seed"]==i
        for r in [x["primary"],x["cold"],x["reference"],*x.get("budgets",[])]:
            if r["cost"] is not None:
                assert r["verdict"]=="VALID" and r["lower"]<=r["cost"]==r["objective"]
                assert len(r["trains"])==20 and r["metrics"]["full_scope"]


def test_resumed_identical(tmp_path,monkeypatch):
    monkeypatch.setattr(run,"job",lambda i:dict(result=i))
    monkeypatch.setattr(run,"IDS",[7])
    monkeypatch.setattr(run,"verify",lambda:"trial")
    def stop(*args):
        raise KeyboardInterrupt
    with monkeypatch.context() as m:
        m.setattr(run.os,"replace",stop)
        with pytest.raises(KeyboardInterrupt):
            run.execute("trial",7,tmp_path)
    assert not (tmp_path/"7.json").exists()
    run.execute("trial",7,tmp_path)
    run.main(tmp_path,1,False)
    assert run.checkpoint(tmp_path/"7.json","trial",7)["result"]==7
