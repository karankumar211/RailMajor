"""Offline Phase 17. Run from backend. No application storage."""
import os,sys,secrets,time,json,gzip,traceback,platform,ctypes
from pathlib import Path
from time import perf_counter as clock
from concurrent.futures import ProcessPoolExecutor, as_completed
from unittest.mock import patch
os.environ.update(DATABASE_URL="sqlite:///:memory:",ENVIRONMENT="testing",ENABLE_DEMO="false",
    JWT_SECRET=secrets.token_hex(40),OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
from experiments.phase11.teacher import inputs,axes,digest
from experiments.phase8.core import save,sha,encode
from experiments.phase8.runner import peak
from hybrid import engine as eng

ROOT=Path(__file__).parent
DEV=[28002,28003]
SEEDS=list(range(90000,90600))
SIM=SEEDS[:12]
SPEC=dict(seeds=SEEDS,pilot=DEV,sim=SIM,maintenance=SEEDS[:6],horizon=86400,workers_per_solve=1,
          solver_seed=42,solver_seconds=2,deterministic=.01,probe=.25,bootstrap=4000,bootstrap_seed=42,
          control="portfolio plus CP(best), CP(second), CP(third) distinct conventional hints, cycle if fewer",
          primary="Hybrid vs ten alternatives, paired complete valid weighted delay, two-sided exact sign Holm",
          simulation="EDD online, fixed CP, replan once; native known vs hidden closure; zero additive noise")
def read(p):
    return json.loads(p.read_bytes())

def immutable(path,obj):
    if path.exists():
        if read(path)!=obj:raise ValueError("Freeze mismatch "+str(path))
    else:save(path,obj)

def freeze():
    files={}
    for folder in ('app','simulation','hybrid','maintenance','decision_audit','prediction','railway_rl','graph_learning','experiments'):
        for p in Path(folder).rglob('*'):
            if not p.is_file() or '__pycache__' in p.parts:continue
            if 'phase17' in p.parts and p.name not in ('study.py','realized.py'):continue
            if p.suffix in ('','.py','.pt','.pth','.zip','.pkl','.joblib','.onnx','.ubj','.bin','.safetensors','.json','.npz','.txt','.lock'):
                files[p.as_posix()]=sha(p.read_bytes())
    for p in Path('.').glob('requirements*'): files[p.name]=sha(p.read_bytes())
    immutable(ROOT/'freeze.json',dict(files=files,protocol=SPEC,python=platform.python_version()))
    print('Frozen and verified',len(files))

def memory():
    x=(ctypes.c_ulonglong*8)()
    x[0]=64
    ctypes.windll.kernel32.GlobalMemoryStatusEx(x)
    return dict(freeMB=x[2]//1048576,commitFreeMB=x[4]//1048576,peakMB=peak()//1048576)

def job(seed,mode):
    start=clock()
    path=ROOT/mode/f'{seed}.json.gz'
    if path.exists():
        obj=json.loads(gzip.decompress(path.read_bytes()))
        if obj['seed']!=seed:raise ValueError('wrong seed')
        return seed,obj.get('status'),0
    try:
        if mode=='cases':result=plan(seed)
        elif mode=='pilot':
            result=plan(seed)
            from .realized import simulate
            result['sim']=simulate(seed)
        else:
            from .realized import simulate,maintain
            result=(simulate if mode=='sim' else maintain)(seed)
    except Exception:
        result=dict(status='ERROR',error=traceback.format_exc())
    result.update(seed=seed,elapsed=clock()-start,memory=memory())
    save(path,gzip.compress(encode(result),compresslevel=2,mtime=0),True)
    return seed,result['status'],round(result['elapsed'],2)

def plan(seed):
    args=inputs(seed)
    s,st,h,p=args
    captured={}
    gate=eng.gate
    def observe(a,plan):
        report,reason=gate(a,plan)
        captured[report.validation_id]=(plan,report)
        return report,reason
    # Instrument the existing independent gate without changing its return value.
    with patch.object(eng,'gate',observe):
        r=eng.recommend(args)
    rows=r['attempts']
    order=eng.rank({k:rows[k] for k in eng.POLICIES if k in rows})
    for i in (1,2):
        if not order:break
        hint=order[i%len(order)]
        ref=rows[hint]
        tick=clock()
        row=rows['control'+str(i)]=dict(hint_source=hint,eligible=False,verdict='NOT_ASSESSED')
        try:
            pl,stats=eng.providers.optimize(args,captured[ref['validation_id']][0],ref['weighted'])
            row['evidence']=stats
            if pl:
                report,reason=observe(args,pl)
                m=report.metrics
                row.update(validation_id=report.validation_id,verdict=report.verdict,
                    eligible=not reason and m.weighted_delay==stats['objective'] and stats['native'] in ('OPTIMAL','FEASIBLE'),
                    weighted=m.weighted_delay,total=m.total_delay,throughput=m.throughput_per_hour,
                    delays={a.train:max(0,(a.actual if a.actual is not None else a.proposed)-a.scheduled) for a in m.arrivals})
        except Exception:row['failure']=traceback.format_exc()
        row['seconds']=clock()-tick
    for row in rows.values():
        if row.get('validation_id'):
            pl,rep=captured[row['validation_id']]
            row.update(holding=rep.metrics.total_holding,completed=rep.metrics.completed)
    for o in r['options']:o['plan']=o['plan'].model_dump(mode='json')
    return dict(status=r['status'],family=s.config.family,operational=digest(axes(s)),
        classes={t.id:t.train_class for t in s.trains},result=r)

def run(mode,workers):
    freeze()
    if mode=='pilot':seeds=DEV
    else:
        manifest=read(ROOT/'manifest.json')
        assert [r['seed'] for r in manifest['cases']]==SEEDS and manifest['collisions']==[]
        seeds={'cases':SEEDS,'sim':SIM,'maintenance':SPEC['maintenance']}[mode]
    start=clock()
    with ProcessPoolExecutor(workers) as pool:
        futures=[pool.submit(job,k,mode) for k in seeds]
        for n,f in enumerate(as_completed(futures),1):
            data=f.result()
            if n%10==0 or n<=3 or n==len(seeds) or data[1]=='ERROR':
                print(mode,n,'/',len(seeds),data,'elapsed',round(clock()-start),memory(),flush=True)

if __name__=='__main__':
    if sys.argv[1]=='freeze':freeze()
    else:run(sys.argv[1],int(sys.argv[2]))

