"""Gym bridge over the unmodified SimPy online loop, restricted to initial research states."""
from collections import Counter
from copy import copy
from queue import Queue
from threading import Thread
from time import perf_counter
from types import FunctionType
import gymnasium as gym
import numpy as np
from app.services.dispatch.dispatcher import Engine
from simulation.service import Episode,Settings,Stop
from simulation.reservations import reserve
from app.services.validation.validator import validate

N=20
WIDTH=12
SCALE=100000
VERSION="rail-mask-1"

def probe(engine,cursor,now,cfg):
    # Slots are immutable. Reserve against private row lists and private counters.
    e=copy(engine)
    cal=e.cal=copy(engine.cal)
    cal.rows=cal.rows.copy()
    cal.effects=cal.effects.copy()
    for k,v in cal.rows.items():
        cal.rows[k]=v.copy()
    return reserve(e,cursor,now,cfg)[0]

def cost(ep,weighted=True):
    values=[]
    for train,pos in zip(ep.s.trains,ep.state.positions,strict=True):
        assert train.id==pos.train_id
        end=pos.times[-1].actual_arrival
        values.append(max(0,(ep.now if end is None else end)-train.stops[-1].arrival)
                      *(train.priority_weight if weighted else 1))
    return sum(values)

class Bridge(Episode):
    def __init__(self,args,cfg):
        super().__init__(*args,cfg)
        self.send,self.receive=Queue(),Queue()
        self.history_log=[]
        self.probes=Counter()
        self.movement_plan=None
        self.report=None
        self.worker=Thread(target=self.execute,daemon=True)
        self.worker.start()

    def execute(self):
        try:
            result=self.run()
            if self.movement_plan is not None:
                self.report=validate(self.s,self.initial,self.movement_plan,self.p,self.history,self.s.config.horizon)
            self.send.put(("result",result))
        except Exception as error:
            self.send.put(("error",error))

    def online(self):
        # Bind dependencies per episode. No global monkeypatch or duplicate movement rules.
        ep=self
        class Capture(Engine):
            def __init__(self,*a,**kw):
                super().__init__(*a,**kw)
                ep.engine=self
            def finish(self):
                ep.movement_plan=super().finish()
                return ep.movement_plan
        def priority(rows,*a,**kw):
            ready=sorted(rows,*a,**kw)
            if not ready or not hasattr(ready[0],"train") or any(c.running for c in ready):
                return ready
            if len(ready)==1 and ep.history_log:
                return ready
            return ep.select(ready)
        original=Episode.online
        loop=FunctionType(original.__code__,dict(original.__globals__,Engine=Capture,sorted=priority))
        yield from loop(self)

    def select(self,ready):
        engine=self.engine
        keys=[c.train.initial_position if not c.rows else engine.arcs[c.train.route[c.index]].block
              for c in ready]
        counts=Counter(keys)
        mask=np.zeros(N+1,dtype=bool)
        features=np.zeros((N,WIDTH),dtype=np.float32)
        for j,(c,key) in enumerate(zip(ready,keys)):
            fails=probe(engine,c,self.now,self.cfg)
            mask[j]=not fails
            if fails: self.probes[fails[0].code]+=1
            t=c.train
            active=[d for d in self.effects if d.target==key and d.start<=self.now<d.end]
            features[j]=[1,t.priority_weight/4,self.pos(t.id).delay/86400,(self.now-c.request)/86400,
                sum(r==key for r,_ in self.mon.active.values())/N,(counts[key]-1)/N,
                (len(t.route)-c.index)/20,len(active)/10,(t.stops[-1].arrival-self.now)/86400,
                self.now/86400,int(bool(c.rows)),int(mask[j])]
        if not mask.any() or (self.history_log and mask.sum()==1):
            return ready
        when=perf_counter()
        self.send.put(("choice",(features.flatten(),mask,tuple(c.train.id for c in ready))))
        action=self.receive.get()
        self.deadline+=perf_counter()-when
        if action is None: raise Stop("CANCELLED","RESET")
        if not mask[action]: raise Stop("FAILED","MASK")
        chosen=ready.pop(action)
        self.history_log.append(dict(time=self.now,train=chosen.train.id,index=chosen.index,slot=action,
            legal=int(mask.sum()),ready=len(keys),decision=len(self.decisions)))
        return [chosen,*ready]

class RailEnv(gym.Env):
    metadata={"render_modes":[]}
    def __init__(self,factory,weighted=True):
        self.factory=factory
        self.weighted=weighted
        self.action_space=gym.spaces.Discrete(N+1)
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,(N*WIDTH,),dtype=np.float32)
        self.ep=None
        self.waiting=False

    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        self.close()
        args,cfg=self.factory(seed,options or {})
        if (len(args[0].trains)>N or args[1].state_version!=1 or cfg.mode!="online"
            or (cfg.stochastic and any((cfg.run_extra,cfg.release_extra,cfg.dwell_extra)))):
            raise ValueError("unsupported scope or unobserved duration noise")
        self.ep=Bridge(args,cfg)
        self.previous=self.illegal=0
        self.done=False
        self.result=None
        self._pull()
        return self.obs.copy(),{"time":self.ep.now}

    def _pull(self):
        kind,data=self.ep.send.get(timeout=self.ep.cfg.wall+10)
        self.waiting=kind=="choice"
        if kind=="error": raise data
        if self.waiting:
            self.obs,self.mask,self.ids=data
        else:
            self.result=data
            self.obs=np.zeros(N*WIDTH,dtype=np.float32)
            self.mask=np.zeros(N+1,dtype=bool)
            self.mask[N]=True
            self.ids=()

    def action_masks(self):
        return self.mask.copy()

    def step(self,action):
        if self.done: raise RuntimeError("reset required")
        if not self.action_space.contains(action) or not self.mask[int(action)]:
            self.illegal+=1
            raise ValueError("masked action")
        if self.waiting:
            self.ep.receive.put(int(action))
            self._pull()
        current=cost(self.ep,self.weighted)
        info=dict(time=self.ep.now,illegal=self.illegal)
        truncated=False
        if self.result is not None:
            self.done=True
            ep,r=self.ep,self.result
            metrics=r["metrics"]
            valid=(r["status"]=="COMPLETED" and not r["findings"] and ep.report is not None
                   and ep.report.verdict=="VALID" and ep.report.metrics.full_scope
                   and metrics["completed"]==len(ep.s.trains))
            if valid:
                assert current==metrics["weighted" if self.weighted else "total"]
                assert ep.report.metrics.weighted_delay==metrics["weighted"]
                assert all(r["decisions"][a["decision"]]["selected"] and
                    r["decisions"][a["decision"]]["train"]==a["train"] for a in ep.history_log)
            else:
                current+=ep.s.config.horizon*(1+sum(t.priority_weight for t in ep.s.trains))
            truncated=r["status"] in ("TIMEOUT","CANCELLED","TRUNCATED","HORIZON_LIMITED")
            info.update(valid=valid,status=r["status"],reason=r["reason"],unfinished=metrics["unfinished"],
                        weighted=metrics["weighted"],completed=metrics["completed"])
        reward=(self.previous-current)/SCALE
        self.previous=current
        return self.obs.copy(),reward,self.done and not truncated,truncated,info

    def close(self):
        if self.ep is not None:
            if self.waiting: self.ep.receive.put(None)
            self.ep.worker.join(timeout=3)
            self.waiting=False
            self.ep=None

