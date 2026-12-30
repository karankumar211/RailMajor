import gzip,json,random,io,platform
from time import perf_counter
from importlib.metadata import version
import numpy as np
from sklearn.metrics import balanced_accuracy_score,log_loss
from graph_learning.models import Batch,t,Net,norm,tensors
from .teacher import ROOT,save,encode,digest
from hashlib import sha256

t.set_num_threads(1)
spec=json.loads((ROOT/"protocol.json").read_text())
def load(part):
    return [json.loads(gzip.decompress(p.read_bytes())) for p in sorted((ROOT/part).glob("[0-9]*.json.gz"))]
def prep(rows,mode="full"):
    data=[]
    for r in rows:
        if not r["meta"]["labels"]: continue
        b=tensors(r["graph"],mode)
        b.y=t.tensor([u[0] for u in r["labels"]],dtype=t.float)
        data.append(b)
    return data
def batches(data):
    return [Batch.from_data_list(data[k:k+24]) for k in range(0,len(data),24)]
def fit(name,seed,width,train,val,tag="main"):
    key=f"{tag}-{name}-{width}-{seed}"
    path=ROOT/"fits"/(key+".json")
    if path.exists():
        row=json.loads(path.read_text())
        assert row["sha"]==sha256(path.with_suffix(".pt").read_bytes()).hexdigest()
        return row
    start=perf_counter()
    t.manual_seed(seed)
    model=Net(name,norm(Batch.from_data_list(train)),width)
    opt=t.optim.AdamW(model.parameters(),lr=.001)
    curve=[]
    best=float("inf")
    tr=batches(train)
    va=batches(val)
    y=t.cat([b.y for b in va])
    counts=[len(b.y) for b in val]
    for epoch in range(28):
        model.train()
        losses=[]
        random.Random(seed+epoch).shuffle(tr)
        for b in tr:
            opt.zero_grad()
            loss=t.nn.functional.binary_cross_entropy_with_logits(model(b),b.y)
            loss.backward()
            opt.step()
            losses.append(loss.item())
        model.eval()
        with t.no_grad():
            z=t.cat([model(b) for b in va])
            score=t.nn.functional.binary_cross_entropy_with_logits(z,y).item()
        curve.append([np.mean(losses),score])
        if score<best:
            best,at=score,epoch
            buf=io.BytesIO()
            t.save(model.state_dict(),buf)
            pred=z.clone()
        if epoch-at>=5: break
    save(path.with_suffix(".pt"),buf.getvalue(),True)
    row=dict(name=name,key=key,width=width,seed=seed,epochs=curve,epoch=at+1,
        parameters=sum(p.numel() for p in model.parameters()),loss=best,
        balanced=balanced_accuracy_score(y,pred>0),
        accuracy=float(((pred>0)==y).float().mean()),
        scenario=np.mean([a.float().mean().item() for a in ((pred>0)==y).split(counts)]),
        sha=sha256(buf.getvalue()).hexdigest(),seconds=perf_counter()-start,bytes=buf.tell())
    save(path,row)
    print(key,round(row["balanced"],4),round(row["seconds"],2))
    return row

def audit():
    rows=json.loads((ROOT/"formal.json").read_text())
    seen={r["operational"] for r in json.loads((ROOT.parent/"phase10/scenario_manifest.json").read_text())}
    for r in rows:
        if r["operational"] in seen: raise ValueError("collision")
        seen.add(r["operational"])
    for key,val in dict(seed_partitions=spec["splits"],scenario_manifest=rows,
        leakage_audit=dict(unique=len(rows),prior_phase10_collisions=0),
        experiment_manifest=dict(protocol=spec,hardware=platform.platform(),threads=1,optimizer="AdamW"),
        dependency_manifest={k:version(k) for k in ("torch","torch-geometric","numpy","scikit-learn","ortools")},
        dataset_manifest={k:sha256(encode(load(k))).hexdigest() for k in spec["splits"]}).items():save(ROOT/(key+".json"),val)
    save(ROOT/"teacher_attempts.jsonl",b"".join(encode(r)+b"\n" for r in rows),True)
    for part,n in zip(spec["splits"],[180,36,36,72,0]):
        usable=[r for r in rows if r["part"]==part and r["labels"]]
        print(part,len(usable),sum(r["labels"] for r in usable))
        assert len(usable)>=n and len({r["family"] for r in usable})==6

if __name__=="__main__":
    audit()
    train,val=map(lambda k:prep(load(k)),("train","validation"))
    results=[]
    for w in spec["width"]:
        for name in spec["models"]:
            if w==48 and name=="linear": continue
            for seed in spec["seeds"]:
                results.append(fit(name,seed,w,train,val))
    for f in ["training","hyperparameter"]:
        save(ROOT/(f+"_results.jsonl"),b"".join(encode(r)+b"\n" for r in results),True)
    save(ROOT/"validation_results.json",results)

