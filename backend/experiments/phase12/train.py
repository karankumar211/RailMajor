"""CPU study. A checkpoint is a complete independent rollout segment boundary."""
from .common import *
import sys,io,torch,random,hashlib
from sb3_contrib import MaskablePPO

torch.set_num_threads(1)
class StudyEnv(RailEnv):
    def __init__(self,order,weighted):
        self.order=order
        self.records=[]
        self.at=-1
        super().__init__(self.source,weighted)
    def source(self,_,opts):
        self.at+=1
        self.seed_id=self.order[self.at%len(self.order)]
        return factory(self.seed_id,{})
    def reset(self,**kw):
        self.total=0
        return super().reset(**kw)
    def step(self,a):
        out=super().step(a)
        self.total+=out[1]
        if self.done:
            self.records.append(dict(summary(self.result),seed=self.seed_id,reward=self.total,
                valid=out[-1]["valid"],illegal=self.illegal,steps=len(self.ep.history_log),
                rejected=self.ep.probes,invalid_transitions=len(self.result["rejected"])))
        return out

class Logged(MaskablePPO):
    def train(self):
        super().train()
        self.losses.append(dict(step=self.num_timesteps,**{k.split("/")[1]:float(v)
            for k,v in self.logger.name_to_value.items() if k in
            ("train/policy_gradient_loss","train/value_loss","train/entropy_loss","train/approx_kl")}))

def segment(seed,index,weighted=True,pilot=False):
    run="pilot" if pilot else ("weighted" if weighted else "total")+str(seed)
    folder=ROOT/"training"/run
    path=folder/f"{index}.json"
    checkpoint=path.with_suffix(".pt")
    prior=folder/f"{index-1}.json"
    steps=128 if pilot else json.loads((ROOT/"protocol.json").read_text())["steps"]
    signature=digest([run,index,steps,SPLITS,"v1"])
    if path.exists():
        result=json.loads(path.read_bytes())
        if result["signature"]!=signature or result["sha"]!=hashlib.sha256(checkpoint.read_bytes()).hexdigest():
            raise ValueError("checkpoint mismatch")
        return result
    tick=perf_counter()
    order=list(seeds("pilot" if pilot else "train"))
    random.Random(seed+index).shuffle(order)
    env=StudyEnv(order,weighted)
    model=Logged("MlpPolicy",env,seed=seed+index,n_steps=128,batch_size=64,n_epochs=4,
        learning_rate=.0003,gamma=1.,gae_lambda=.95,ent_coef=.01,policy_kwargs=dict(net_arch=[64,64]),device="cpu")
    model.losses=[]
    if index:
        blob=prior.with_suffix(".pt").read_bytes()
        if hashlib.sha256(blob).hexdigest()!=json.loads(prior.read_bytes())["sha"]:
            raise ValueError("resume integrity")
        state=torch.load(io.BytesIO(blob),weights_only=True,map_location="cpu")
        model.policy.load_state_dict(state["policy"])
        model.policy.optimizer.load_state_dict(state["optimizer"])
    try:
        model.learn(steps,progress_bar=False)
        tail=dict(seed=env.seed_id,actions=len(env.ep.history_log),reward=env.total)
    finally:
        env.close()
    elapsed=perf_counter()-tick
    stream=io.BytesIO()
    torch.save(dict(policy=model.policy.state_dict(),optimizer=model.policy.optimizer.state_dict()),stream)
    raw=stream.getvalue()
    save(checkpoint,raw,True)
    record=dict(run=run,index=index,signature=signature,seed=seed,weighted=weighted,steps=steps,
        sha=hashlib.sha256(raw).hexdigest(),seconds=elapsed,episodes=env.records,segment_tail=tail,
        losses=model.losses,throughput=steps/elapsed)
    save(path,record)
    print(run,index,len(env.records),elapsed,record["throughput"],model.losses[-1])
    return record

if __name__=="__main__":
    if sys.argv[1]=="pilot":
        segment(120,0,pilot=True)
    else:
        protocol=json.loads((ROOT/"protocol.json").read_text())
        for seed in protocol["seeds"]:
            for i in range(protocol["segments"]):segment(seed,i)
        for i in range(protocol["segments"]):segment(protocol["seeds"][0],i,False)
