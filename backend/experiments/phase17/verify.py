"""Rebuild inputs and validate persisted evidence independently of ranking."""
from .study import ROOT,inputs,eng,digest,axes,immutable,read,freeze
from .realized import replay
import gzip,json,time,sys


def load(folder,k):
    return json.loads(gzip.decompress((ROOT/folder/f'{k}.json.gz').read_bytes()))


def check(args,o):
    plan=eng.DispatchPlan.model_validate(o['plan'])
    rep,reason=eng.gate(args,plan)
    assert reason is None and rep.validation_id==o['validation_id']
    assert (rep.metrics.weighted_delay,rep.metrics.total_delay)==(o['weighted'],o['total'])
    return plan


def verify(c):
    k=c['seed']
    args=inputs(k)
    s,st,h,p=args
    assert eng.replay(s,h)==st
    assert (s.fingerprint,st.snapshot_fingerprint,digest(axes(s)),digest(p.model_dump()))==tuple(
        c[key] for key in ('scenario','snapshot','operational','policy'))
    obj=load('cases',k)
    row=dict(seed=k,status=obj['status'],options=0,maintenance=0,work=0,events=0,prefix={})
    if 'result' in obj:
        r=obj['result']
        assert r['advisory'] and not r['approved'] and r['snapshot']==c['snapshot']
        assert obj['operational']==c['operational']
        assert eng.rank(r['attempts'])[:3]==[o['source'] for o in r['options']]
        for o in r['options']:
            plan=check(args,o)
            if not row['options']:
                for key,patch in [('stale',dict(snapshot_fingerprint='0'*64)),('corrupt',dict(trains=plan.trains[:-1]))]:
                    _,reason=eng.gate(args,plan.model_copy(update=patch))
                    assert reason and (key!='stale' or reason=='STALE_OR_UNBOUND')
                    row[key]=reason
            row['options']+=1
    if k<90006:
        from maintenance.planner import prepare,branch,verify_work
        from maintenance.windows import Program
        m=load('maintenance',k).get('result')
        if m:
            assert m['advisory'] and not m['authorized']
            requests=prepare(args,Program(requests=m['requests']))
            for o in m['options']:
                hyp,windows=branch(args,requests,[w['start'] for w in o['windows']])
                plan=check(hyp,o)
                verify_work(requests,windows,hyp[0],plan)
                assert o['fulfilled']==len(requests)
                row['maintenance']+=1
                row['work']+=len(requests)
    if k<90012:
        known={}
        for a in load('sim',k).get('rows',[]):
            if 'result' not in a:continue
            r=a['result']
            events=r['events']
            assert a['replay'] and replay(s,events).snapshot_fingerprint==r['final']
            row['events']+=1
            if a['surprise']:
                cut=min(w['start'] for w in a['settings']['unexpected'])
                def prefix(seq):
                    return [e for e in seq if e['time']<cut]
                row['prefix'][a['mode']]=prefix(events)==prefix(known.get(a['mode'],[]))
            else:known[a['mode']]=events
    return row


if __name__=='__main__':
    freeze()
    manifest=read(ROOT/'manifest.json')
    for c in manifest['cases'][12:]+manifest['cases'][:12]:
        k=c['seed']
        out=ROOT/'checks'/f'{k}.json'
        if out.exists():continue
        if 'follow' in sys.argv:
            while not (ROOT/'cases'/f'{k}.json.gz').exists():time.sleep(3)
        row=verify(c)
        if k%50==0 or k==90012:print(row,flush=True)
        immutable(out,row)

