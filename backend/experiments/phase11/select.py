from .train import *
from app.services.dispatch.policies import POLICIES
import sklearn.metrics as sk
from scipy.special import expit
from scipy.optimize import minimize_scalar

def read(name):
    return json.loads((ROOT/(name+".json")).read_bytes())

def restore(row):
    raw=(ROOT/"fits"/(row["key"]+".pt")).read_bytes()
    assert sha256(raw).hexdigest()==row["sha"]
    state=t.load(io.BytesIO(raw),map_location="cpu",weights_only=True)
    m=Net(row["name"],[state[k] for k in ("mu","sd","zm","zs")],row["width"])
    m.load_state_dict(state)
    return m.eval()

@t.inference_mode()
def logits(row,data):
    model=restore(row)
    return t.cat([model(b) for b in batches(data)]).numpy().astype(float)

def scores(y,p,lens):
    vote=p>=.5
    scenario=np.array([v.mean() for v in np.split(y==vote,np.cumsum(lens)[:-1])])
    bins=[]
    for j in range(10):
        mask=np.minimum((p*10).astype(int),9)==j
        if mask.any():
            bins.append([int(mask.sum()),float(p[mask].mean()),float(y[mask].mean())])
    return dict(accuracy=float((vote==y).mean()),balanced=sk.balanced_accuracy_score(y,vote),
        precision=sk.precision_score(y,vote,zero_division=0),recall=sk.recall_score(y,vote,zero_division=0),
        f1=sk.f1_score(y,vote,zero_division=0),roc=sk.roc_auc_score(y,p),pr=sk.average_precision_score(y,p),
        brier=sk.brier_score_loss(y,p),loss=sk.log_loss(y,p),bins=bins,
        ece=sum(n*abs(a-b) for n,a,b in bins)/len(y),matrix=sk.confusion_matrix(y,vote).tolist(),
        scenario=float(scenario.mean()),cases=scenario.tolist(),coverage=1)

def truth(rows):
    return np.array([x[0] for r in rows for x in r["labels"]]),[len(r["labels"]) for r in rows]

def baseline(rows):
    votes=np.array([q["votes"] for r in rows for q in r["graph"]["pairs"]],float)
    return dict(zip(POLICIES,votes.T),random=np.random.default_rng(42).integers(0,2,len(votes)).astype(float))

if __name__=="__main__":
    results=read("validation_results")
    def rank(r):return (r["balanced"],r["scenario"],-r["loss"],-r.get("parameters",0))
    winners={name:max((r for r in results if r["name"]==name),key=rank) for name in spec["models"]}
    val=load("validation")
    y,l=truth(val)
    base={k:scores(y,p,l) for k,p in baseline(val).items()}
    save(ROOT/"baseline_results.json",base)
    allscores={**base,**winners}
    best=max(allscores,key=lambda k:rank(allscores[k]))
    gnn=max(spec["models"][2:],key=lambda k:rank(winners[k]))
    ref=max(base,key=lambda k:rank(base[k]))
    cal=load("calibration")
    data=prep(cal)
    yc,lc=truth(cal)
    temps={}
    for name,row in winners.items():
        z=logits(row,data)
        temps[name]=float(minimize_scalar(lambda a:sk.log_loss(yc,expit(z/a)),bounds=(.1,10),method="bounded").x)
    print(best,gnn,ref,temps,{k:round(r["balanced"],4) for k,r in allscores.items()})
    save(ROOT/"selection.json",dict(preferred=best,gnn=gnn,reference=ref,models=winners,temperatures=temps,
        threshold=.6,dataset=read("dataset_manifest"),protocol=digest(spec)))
    train=load("train")
    row=winners[gnn]
    def study(rows,mode):
        return fit(gnn,row["seed"],row["width"],prep(rows,mode),prep(val,mode),mode+str(len(rows)))
    save(ROOT/"learning_curves.json",{str(n):study(train[:n],"full") for n in [20,40,80,120]}|{"192":row})
    save(ROOT/"ablation_results.json",{mode:study(train,mode) for mode in
        ("resources","conflicts","attributes","restrictions","history","priority")}|dict(
        full=row,no_eta=row,no_message_passing=winners["MLP"],typed=winners["typed"],homogeneous=winners["SAGE"]))
