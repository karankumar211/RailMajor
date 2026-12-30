"""Publish figures from the saved summary and row-level evidence."""
from pathlib import Path
import json,re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

D=Path(__file__).parent
OUT=D/'charts'
OUT.mkdir(exist_ok=True)
def data(k):
    return json.loads((D/(k+'.json')).read_bytes())

green,brass,ink,copper='#406B55','#C5A36A','#111C18','#B8633C'
plt.rcParams.update({'font.size':10,'axes.titleweight':'bold','axes.spines.top':False,
    'axes.spines.right':False,'axes.edgecolor':'#bdc9c0','text.color':ink,'svg.fonttype':'none',
    'svg.hashsalt':'rail17','axes.axisbelow':True,'axes.grid':True,'grid.alpha':.18})
s=data('summary')
p=s['plans']
plans=data('planning')
sim=s['simulation']
methods=['FCFS','STATIC','EDD','DELAY','AGING','Portfolio','CP','GNN-CP','PPO-CP','MultiHint','Hybrid']
def new(title,label='',size=(8,4.6)):
    fig,ax=plt.subplots(figsize=size,layout='constrained')
    ax.set_title(title,loc='left',pad=14)
    ax.set_xlabel(label)
    return ax

def done(name):
    for ext in ['svg','png']:
        plt.savefig(OUT/(name+'.'+ext),dpi=300,metadata={'Date':None} if ext=='svg' else None)
    plt.close()

def bars(title,d,unit,name,fmt=',.1f'):
    ax=new(title,unit)
    b=ax.barh(list(d),list(d.values()),color=[copper if k in ('Hybrid','best') else green for k in d])
    ax.invert_yaxis()
    ax.bar_label(b,labels=[format(v,fmt) for v in d.values()],padding=5,fontsize=9)
    ax.margins(x=.21)
    done(name)

ax=new('RailOpt AI   /   frozen synthetic evaluation',size=(9,5))
ax.axis('off')
def node(x,y,text,fc=green):
    ax.text(x,y,text,ha='center',va='center',transform=ax.transAxes,color='white',
        bbox=dict(facecolor=fc,edgecolor='none',pad=8))
def link(x,y,u,v):
    ax.annotate('',(u,v),(x,y),xycoords='axes fraction',arrowprops=dict(arrowstyle='->',color=ink))
node(.5,.91,'Scenario + policy   /   replayed twin   /   conflicts',ink)
for x,t in zip([.17,.5,.83],['Five dispatch rules','GNN + masked PPO','ETA evidence']):
    node(x,.69,t)
    link(.5,.855,x,.755)
node(.33,.47,'CP-SAT   /   matched hint budgets',copper)
link(.17,.635,.28,.53)
link(.50,.635,.38,.53)
node(.33,.26,'Independent validation + ranking',ink)
link(.33,.415,.33,.32)
node(.81,.26,'Simulation + replay',green)
link(.83,.635,.51,.11)
node(.5,.06,'Advisory console + decision audit',ink)
link(.33,.205,.41,.12)
link(.81,.20,.63,.115)
done('01-architecture')
for key,title,unit,file,fmt in [
    ('weighted','Mean assessed weighted delay','Priority-seconds','02-weighted',',.0f'),
    ('total','Mean assessed total delay','Train-seconds','03-total',',.0f'),
    ('throughput','Planned throughput over 24 hours','Trains per hour','05-throughput','.3f'),
    ('seconds','Mean planning time including hint preparation','Seconds per snapshot','06-runtime','.3f')]:
    bars(title,{k:p[k][key]['mean'] for k in methods},unit,file,fmt)
def costs(method):
    return {r['seed']:r['weighted'] for r in plans if r['method']==method and r['available']}
x,y=costs('EDD'),costs('Hybrid')
keys=sorted(x.keys()&y.keys())
ax=new('Savings by matched scenario','Reserved seed')
ax.axhline(0,color=ink,lw=.8)
for f in sorted(p['Hybrid']['families']):
    ks=[r['seed'] for r in plans if r['method']=='Hybrid' and r['seed'] in keys and r['family']==f]
    ax.scatter(ks,[(x[k]-y[k])/1000 for k in ks],s=10,label=f)
ax.set_ylabel('EDD minus Hybrid (thousand priority-s)')
ax.legend(ncols=3,fontsize=8)
done('04-scenarios')
ax=new('Solver uncertainty by hint source','Reported relative gap (%)')
names=['CP','GNN-CP','PPO-CP','control1','control2']
attempts=data('attempts')
ax.boxplot([[100*r['relative_gap'] for r in attempts if r['method']==k and r['relative_gap'] is not None] for k in names],
    orientation='horizontal',tick_labels=names,medianprops={'color':copper},flierprops={'markersize':2})
done('07-gaps')
ax=new('One point per matched scenario','EDD (thousand priority-s)')
ax.scatter([x[k]/1000 for k in keys],[y[k]/1000 for k in keys],color=green,s=14,alpha=.55)
bounds=[min(min(x.values()),min(y.values()))/1000,max(max(x.values()),max(y.values()))/1000]
ax.plot(bounds,bounds,color=copper,ls='--',label='Parity')
ax.legend()
ax.set_ylabel('Hybrid (thousand priority-s)')
done('08-matched')
ax=new('Paired mean savings with marginal 95% bootstrap intervals','Comparator minus Hybrid (thousand priority-s)')
ax.axvline(0,color=ink,ls='--')
for k,r in s['paired'].items():
    ax.plot([r['low']/1000,r['high']/1000],[k,k],color=green,lw=2)
    ax.scatter(r['delta']/1000,k,color=copper,zorder=3)
done('09-confidence')
bars('First-ranked source after deduplication',{k:p['Hybrid']['selection'].get(k,0) for k in methods[:5]+['CP','GNN','PPO','GNN-CP','PPO-CP']},'Snapshots','10-selection','d')
bars('Budget control   /   mean assessed cost',{k:p[k]['weighted']['mean'] for k in ['Portfolio','CP','MultiHint','Hybrid']},'Priority-seconds','11-ablation',',.0f')
ax=new('Mean individual delay by train class','Minutes')
for k,m in zip(['EDD','CP','MultiHint','Hybrid'],['o','x','+','s']):
    ax.scatter([v['mean']/60 for v in p[k]['classes'].values()],list(p[k]['classes']),label=k,marker=m)
ax.legend()
done('12-fairness')
episodes=data('simulation')
ax=new('Realized response to unexpected disruptions','Reserved seed')
for k,m in [('Hidden online','o'),('Hidden replan','s'),('Hidden fixed','x')]:
    group=[r for r in episodes if r['method']==k and r['status']=='COMPLETED']
    ax.scatter([r['seed'] for r in group],[r['weighted']/1000 for r in group],label=k+'  n='+str(len(group)),marker=m,s=48)
ax.set_ylabel('Completed episodes (thousand priority-s)')
ax.legend()
done('13-recovery')
ax=new('Episode outcomes including withheld plans','Episodes')
left=np.zeros(len(sim))
for status,col in [('COMPLETED',green),('STALLED',copper)]:
    counts=[v['status'].get(status,0) for v in sim.values()]
    ax.barh(list(sim),counts,left=left,color=col,label=status)
    left+=counts
ax.legend(loc='lower center',bbox_to_anchor=(.5,-.32),ncols=2)
done('14-outcomes')
bars('Maintenance window search   /   reference excludes work',{k:v['mean'] for k,v in s['maintenance'].items()},'Mean priority-seconds','15-maintenance',',.0f')
ax=new('Archived Phase 15 chain verification','Audit events')
points=data('../phase15/results')['points']
ax.plot([r['n'] for r in points],[r['verify_ms'] for r in points],'o-',color=green)
ax.set_ylabel('Verification time (ms)')
done('16-audit')
record=(D.parents[2]/'docs/VERIFICATION.md').read_text(encoding='utf8')
counts=[528,547,576,593,606]
assert all(str(n)+' passed' in record for n in counts)
counts.append(int(re.search(r'(\d+) passed',data('qa')['pytest'])[1]))
bars('Backend regression history',dict(zip(['Phase '+str(n) for n in range(12,18)],counts)),'Tests passed','17-tests','d')
checks=s['checks']
bars('Independent verification   /   completed checks',{'Twin replay':checks['n'],'Returned schedules':checks['options'],
    'Incomplete rejection':checks['corrupt'].get('INVALID',0),'Stale rejection':checks['stale'].get('STALE_OR_UNBOUND',0),
    'Episode replay':checks['events'],'Work schedules':checks['maintenance'],'Work obligations':checks['work']},'Checks','18-validation','d')

