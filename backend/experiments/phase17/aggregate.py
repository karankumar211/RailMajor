"""Only read checkpoint evidence. No scheduling or optimization calls."""
from .verify import load
from .study import ROOT,SPEC,save,read
from collections import Counter,defaultdict
import io,csv,math
import numpy as np

FIVE=['FCFS','STATIC','EDD','DELAY','AGING']
ARMS=FIVE+['Portfolio','CP','GNN-CP','PPO-CP','MultiHint','Hybrid']
SOLVES=['CP','GNN-CP','PPO-CP','control1','control2']


def export(name,rows):
    save(ROOT/(name+'.json'),rows)
    stream=io.StringIO(newline='')
    w=csv.DictWriter(stream,list(dict.fromkeys(k for r in rows for k in r)))
    w.writeheader()
    w.writerows(rows)
    save(ROOT/(name+'.csv'),stream.getvalue().encode(),True)


def mean(x):
    return float(np.mean(x)) if len(x) else None


def dist(x):
    return dict(n=len(x),mean=mean(x),p95=float(np.percentile(x,95)) if x else None,
                maximum=max(x,default=None),median=float(np.median(x)) if x else None)


def paired(rows):
    y={r['seed']:r['weighted'] for r in rows if r['method']=='Hybrid' and r['available']}
    rng=np.random.default_rng(SPEC['bootstrap_seed'])
    pairs={}
    for method in ARMS[:-1]:
        costs={r['seed']:r['weighted'] for r in rows if r['method']==method and r['available']}
        keys=sorted(y.keys() & costs.keys())
        if not keys:continue
        d=np.array([costs[k]-y[k] for k in keys],dtype=float)
        w,l=int(sum(d>0)),int(sum(d<0))
        n=w+l
        p=min(1.,2*sum(math.comb(n,i) for i in range(min(w,l)+1))/2**n)
        low,high=np.percentile(rng.choice(d,(SPEC['bootstrap'],len(d))).mean(axis=1),[2.5,97.5])
        pairs[method]=dict(w=w,l=l,tie=len(d)-n,delta=mean(d),low=float(low),high=float(high),
            pct=100*mean(d)/mean([costs[k] for k in keys]),p=p)
    prev=0
    for i,r in enumerate(sorted(pairs.values(),key=lambda r:r['p'])):
        prev=r['holm']=min(1.,max(prev,r['p']*(10-i)))
    return pairs


def planning(seeds):
    rows,attempts,failures=[],[],[]
    delays=defaultdict(list)
    extra=Counter()
    for seed in seeds:
        obj=load('cases',seed)
        r=obj.get('result',{})
        if 'error' in obj:failures.append(dict(seed=seed,error=obj['error']))
        a=r.get('attempts',{})
        for name,v in a.items():
            ev=v.get('evidence',{})
            attempts.append(dict(seed=seed,method=name,eligible=v['eligible'],verdict=v['verdict'],
                reason=v.get('reason'),error=v.get('failure',v.get('error')),weighted=v.get('weighted'),
                seconds=v['seconds'],hint=v.get('hint_source'),
                **{k:ev.get(k) for k in ('native','wall','termination','relative_gap','exact')}))
        def best(names):
            return min((n for n in names if a.get(n,{}).get('eligible')),key=lambda n:a[n]['weighted'],default=None)
        winner=r['options'][0]['source'] if r.get('options') else None
        group=FIVE+['CP','control1','control2']
        candidates=dict(Portfolio=r.get('portfolio'),MultiHint=best(group),Hybrid=winner)
        deps={'Portfolio':FIVE,'CP':FIVE+['CP'],'MultiHint':group,'Hybrid':list(a.keys()-{'control1','control2'}),
              'GNN-CP':['GNN','GNN-CP'],'PPO-CP':['PPO','PPO-CP']}
        core=best(FIVE+['CP'])
        if winner and core:
            for key,n in [('Hybrid',winner),('MultiHint',candidates['MultiHint'])]:
                extra[key]+=a[n]['weighted']<a[core]['weighted']
            extra['three_each']+=all(a.get(n,{}).get('evidence',{}).get('wall') is not None for n in SOLVES)
        for method in ARMS:
            source=candidates.get(method,method)
            v=a.get(source,{})
            ok=v.get('eligible',False)
            parts=[a[n] for n in sorted(deps.get(method,[method])) if n in a]
            times=[x['evidence']['wall'] for x in parts if 'wall' in x.get('evidence',{})]
            row=dict(seed=seed,family=obj.get('family'),method=method,source=source,available=ok,
                fallback=r.get('fallback') if method=='Hybrid' else None,
                seconds=r.get('seconds') if method=='Hybrid' else sum(x['seconds'] for x in parts) if parts else None,
                solver=sum(times) if times else None,calls=len(times),gap=v.get('evidence',{}).get('relative_gap'))
            if ok:
                row.update({k:v[k] for k in ('weighted','total','holding','completed','throughput')})
                assert sum(v['delays'].values())==v['total'] and len(v['delays'])==20
                for train,d in v['delays'].items():
                    delays[method,obj['classes'][train]].append(d)
            rows.append(row)
    out={}
    for name in ARMS:
        group=[r for r in rows if r['method']==name]
        valid=[r for r in group if r['available']]
        def values(key):
            return [r[key] for r in group if r.get(key)!=None]
        classes={c:dist(ds) for (n,c),ds in sorted(delays.items()) if n==name}
        out[name]=dict(available=len(valid),completed=sum(values('completed')),classes=classes,
            individual=dist([d for (n,c),ds in delays.items() if n==name for d in ds]),
            selection=Counter(r['source'] for r in valid),fallback=sum(bool(x) for x in values('fallback')),
            families={f:mean([r['weighted'] for r in valid if r['family']==f]) for f in sorted({r['family'] for r in valid})},
            **{key:dist(values(key)) for key in ('weighted','total','holding','throughput','seconds','solver','gap')})
    audit={}
    for name in sorted({r['method'] for r in attempts}):
        g=[r for r in attempts if r['method']==name]
        audit[name]=dict(eligible=sum(r['eligible'] for r in g),verdict=Counter(r['verdict'] for r in g),
            native=Counter(str(r['native']) for r in g),exact=sum(bool(r['exact']) for r in g),
            gap=dist([r['relative_gap'] for r in g if r['relative_gap']!=None]))
    return dict(plans=out,paired=paired(rows),audit=audit,extra=extra),rows,attempts,failures


def simulated():
    rows=[]
    journeys=[]
    for seed in SPEC['sim']:
        for a in load('sim',seed)['rows']:
            r=a.get('result',{})
            m=r.get('metrics',{})
            method=('Hidden ' if a['surprise'] else 'Known ')+a['mode']
            row=dict(seed=seed,method=method,status=r.get('status','ERROR'),reason=r.get('reason',a.get('error')),
                calls=len(r.get('calls',[])),fallback=sum(bool(c['fallback']) for c in r.get('calls',[])),
                statuses=' '.join(str(c['native']) for c in r.get('calls',[])),
                replans=sum(t['result']=='REPLAN' for t in r.get('triggers',[])),
                violations=len(r.get('findings',[])),exposures=len(r.get('exposure',[])),
                completed=m.get('completed',0),unfinished=20-m.get('completed',0),seconds=a['elapsed'],
                replay=a.get('replay'),throughput=m.get('throughput'),holding=m.get('holding'),
                weighted=m.get('weighted'),total=m.get('total'))
            rows.append(row)
            for j in m.get('journeys',[]):
                journeys.append(dict(seed=seed,method=method,**{k:j[k] for k in ('train','train_class','delay','complete')}))
            for e in r.get('disruptions',[]):
                if e['unexpected']:
                    assert e['time']==next(x[e['change']] for x in a['settings']['unexpected'] if x['id']==e['id'])
    summary={}
    for name in dict.fromkeys(r['method'] for r in rows):
        group=[r for r in rows if r['method']==name]
        good=[r for r in group if r['status']=='COMPLETED']
        jj=[j for j in journeys if j['method']==name and j['complete']]
        summary[name]=dict(status=Counter(r['status'] for r in group),reasons=Counter(str(r['reason']) for r in group),
            solver=Counter(s for r in group for s in r['statuses'].split()),
            **{k:sum(r[k] for r in group) for k in ('calls','fallback','violations','exposures','completed','unfinished','replans')},
            **{k:dist([r[k] for r in (group if k in ('seconds','throughput') else good) if r[k]!=None])
               for k in ('weighted','total','holding','seconds','throughput')},
            delay=dist([j['delay'] for j in jj]),
            classes={c:dist([j['delay'] for j in jj if j['train_class']==c]) for c in sorted({j['train_class'] for j in jj})})
    return summary,rows,journeys


def maintenance():
    rows=[]
    for seed in SPEC['maintenance']:
        m=load('maintenance',seed)['result']
        for name,option in [('reference',m['reference']),*((k,v.get('option')) for k,v in m['search'].items()),
                            ('best',next(iter(m['options']),None))]:
            o=option or {}
            rows.append(dict(seed=seed,method=name,status=m['status'],required=len(m['requests']),
                available=bool(o),placement=m['search'].get(name,{}).get('placement'),
                **{k:o.get(k) for k in ('weighted','total','additional_weighted','fulfilled','completed','source')}))
    return {name:dist([r['weighted'] for r in rows if r['method']==name and r['available']])
        for name in dict.fromkeys(r['method'] for r in rows)},rows


def main():
    s,rows,attempts,errors=planning(SPEC['seeds'])
    s['simulation'],episodes,trains=simulated()
    s['maintenance'],work=maintenance()
    checks=[read(ROOT/'checks'/f'{k}.json') for k in SPEC['seeds']]
    s['checks']=dict(n=len(checks),prefix=sum(sum(r['prefix'].values()) for r in checks),
        **{key:sum(r[key] for r in checks) for key in ('options','maintenance','work','events')},
        **{key:Counter(str(r.get(key)) for r in checks) for key in ('status','corrupt','stale')})
    for name,table in [('planning',rows),('attempts',attempts),('simulation',episodes),('journeys',trains),
                       ('work',work),('verification',checks)]:
        export(name,table)
    save(ROOT/'exceptions.json',dict(errors=errors,attempts=[a for a in attempts if not a['eligible']],
        simulation=[r for r in episodes if r['status']!='COMPLETED' or r['violations'] or r['exposures']],
        windows=[r for r in work if not r['available']]))
    save(ROOT/'summary.json',s)
    save(ROOT/'analytics.json',dict(n=len(checks),validated=s['checks']['options'],
        plans={k:{key:r[key]['mean'] for key in ('weighted','total','seconds')} for k,r in s['plans'].items()},
        simulation={k:[r['completed'],r['unfinished']] for k,r in s['simulation'].items()},edd=s['paired']['EDD']))
    print(s['checks'],s['paired']['EDD'],s['extra'])

if __name__=='__main__':main()

