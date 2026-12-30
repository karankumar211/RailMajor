from .study import inputs,clock,eng
from experiments.phase9.runner import shocks,Settings,Episode,replay
import traceback


def simulate(seed):
    args=inputs(seed)
    s=args[0]
    rows=[]
    for surprise in (False,True):
        for mode in ('online','fixed','replan'):
            row=dict(mode=mode,surprise=surprise)
            cfg=Settings(seed=700000+seed,policy='EDD',mode=mode,stochastic=surprise,
                run_extra=0,release_extra=0,dwell_extra=0,replans=1,period=0,
                unexpected=shocks(seed,(seed//6)%2) if surprise else ())
            tick=clock()
            try:
                episode=Episode(*args,cfg)
                result=episode.run()
                row.update(settings=cfg.model_dump(mode='json'),result=result,
                    replay=replay(s,result['events']).snapshot_fingerprint==result['final'])
            except Exception:row['error']=traceback.format_exc()
            row['elapsed']=clock()-tick
            rows.append(row)
    return dict(status='RECORDED',rows=rows,family=s.config.family,scenario=s.fingerprint,
                classes={t.id:t.train_class for t in s.trains})


def maintain(seed):
    from experiments.phase14.study import program
    from maintenance.planner import plan_windows
    args=inputs(seed)
    r=plan_windows(args,program(26100+seed-90000))
    for o in r['options']:o['plan']=o['plan'].model_dump(mode='json')
    return dict(status=r['status'],result=r)
