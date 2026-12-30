"""Render measured research tables and in-repository links."""
from pathlib import Path
import json
D=Path(__file__).parent
def data(k):
    return json.loads((D/(k+'.json')).read_bytes())
s=data('summary')
p=s['plans']
sim=s['simulation']
qa=data('qa')
e=s['paired']['EDD']
m=s['paired']['MultiHint']
v=s['checks']
arms=['FCFS','STATIC','EDD','DELAY','AGING','Portfolio','CP','GNN-CP','PPO-CP','MultiHint','Hybrid']
lines=[]
def note(text):
    lines.extend([text.strip(),''])
def fmt(x):
    if x is None:return '-'
    if isinstance(x,float):return f'{x:,.3f}'
    if isinstance(x,dict):return ', '.join(f'{k} {n}' for k,n in x.items()) or '-'
    return str(x)
def table(header,rows):
    lines.append('| '+' | '.join(header.split())+' |')
    lines.append('|'+'---|'*len(header.split()))
    for row in rows:lines.append('| '+' | '.join(map(fmt,row))+' |')
    lines.append('')
def figures(*ns):
    for i in ns:
        file=next((D/'charts').glob(f'{i:02}-*.png'))
        url='../backend/experiments/phase17/charts/'+file.stem
        note(f'![{file.stem[3:].replace("-"," ")}]({url}.png)\n\n[Figure {i} in SVG]({url}.svg)')

note(f"""# RailOpt AI | Final synthetic evaluation

Phase 17 examines planning on {v['n']} held-out scenarios and execution in 72 separate simulator episodes.
The first-ranked hybrid plan reduced mean weighted delay by {e['pct']:.2f}% against EDD
({e['w']} wins, {e['tie']} ties, {e['l']} losses). Against the budget-matched conventional search
the mean difference was {m['delta']:,.1f} priority-seconds in the hybrid's favor
(95% paired interval {m['low']:,.1f} to {m['high']:,.1f}).
These comparisons describe the frozen selection procedure. They cannot isolate the contribution of model training.

## Design and independence

The [protocol](../backend/experiments/phase17/freeze.json) records Python, SHA-256 of 1,480 files,
model weights, configurations, scientific code, the experiment drivers, pilot and evaluation sets.
No retraining or parameter search used final data. The development pilot used 28002 and 28003,
one worker, planning and six episodes per seed. Total times were 45.81 and 26.73 seconds.
Warm planning with controls took 9.24 seconds, suggesting about 92 serial minutes for 600 cases before contention.
Peak pilot worker memory was 422 MiB. Both pilot surprise fixed schedules stalled.

Official seeds 90000 through 90599 use family by seed modulo six, 100 per family, 20 trains each,
an initial journal event and a 86,400 s horizon. Each arm shares the same scenario, twin version,
policy and train roster. The [manifest](../backend/experiments/phase17/manifest.json) binds each input to its digests.
The [historical index](../backend/experiments/phase17/historical.json) covers 3,470 records including
Phases 8 through 14 manifests, earlier generator ranges and additional development cases in protocol.py.
Phase 15 and console fixtures reuse development scenarios. The Phase 8 axes digest includes release,
route, direction, class, capacity and disruption features, excluding scenario identifiers.
After the initial screen, a supplemental audit regenerated 1,264 overlapping historical records.
The original 10000 and 20000 series use loop index modulo six for family, unlike the wider seed-based
grid. The supplement uses those exact assignments and the unenriched 0 to 999 series.
There were zero seed or operational digest intersections with the final set and no within-set duplicates.
This screen depends on recorded partitions and these axes. Shared topology and generator rules remain.
Hand-crafted test fixtures and unrecorded runs cannot be exhaustively screened.

Five processes handled planning in 1,026 s of elapsed batch time. Simulation took 209 s and maintenance
61 s in overlapping runs. Checkpoints are atomic compressed JSON per seed, including errors.
The observer retains the original independent gate and ranking. Only the first ranked option contributes
to hybrid costs. Separate processes ran simulation, maintenance, replay and regression tests during parts of the run.
Windows wall times include contention and cold model imports.""")
figures(1)
note(r"""## Objective and budget

For train $i$, arrival $a_i$, scheduled arrival $s_i$ and priority $w_i$,

$$d_i=\max(0,a_i-s_i),\qquad T=\sum_i d_i,\qquad W=\sum_i w_i d_i.$$

The independent validator supplies train arrivals, full-scope coverage, holding and costs.
Feasibility requires a bound snapshot and policy, route continuity, release, resource, headway,
platform, dwell and disruption constraints under the synthetic model. The portfolio minimizes $W$
over FCFS, static priority, earliest due date, most delayed first and dynamic aging.
The CP arm uses the best eligible conventional hint. GNN-CP and PPO-CP each solve from their own proposal.
MultiHint takes the minimum over the conventional portfolio and three solves from the first three distinct
ranked conventional schedules, cycling when necessary. Hybrid considers the five rules, CP,
both learned proposals and both assisted solutions. Identical schedules collapse before ranking.
The fixed tie order is EDD, STATIC, FCFS, AGING, DELAY, CP, GNN-CP, PPO-CP, GNN, PPO.
ETA estimates are explanatory. Learned outputs have no independent authority.

Each planning solve uses the Phase 8 Tight model, one worker, seed 42, a 2 s wall cap and
0.01 deterministic limit. Complete hints get a separate fixed-variable probe capped at 0.25 s.
A bounded feasible incumbent is eligible after validation. Optimality requires proof.
Reported relative gap is $(W-L)/|W|$ for positive incumbent cost and lower bound $L$.
Gaps refer to individual solves. They do not certify the portfolio or learned policy.

## Assessed plans

Costs are priority-seconds (W) and seconds (T). P95 and maximum pool individual train delays.
Holding is summed per schedule then averaged. Coverage counts completed trains out of 12,000.
Planned throughput divides completed trains by 24 h. Equal throughput follows from roster coverage.""")
table('Arm Valid Trains W-mean W-median T-mean P95-s Max-s Hold-s Trains/h',
    ([k,p[k]['available'],p[k]['completed'],p[k]['weighted']['mean'],p[k]['weighted']['median'],
      p[k]['total']['mean'],p[k]['individual']['p95'],p[k]['individual']['maximum'],
      p[k]['holding']['mean'],p[k]['throughput']['mean']] for k in arms))
figures(2,3,5)
note("""### Runtime and independent eligibility

Seconds are mean and P95 measured serial stage totals per input, including preparation and validation.
Portfolio and CP include conventional prerequisites. Assisted arms include their own proposal.
MultiHint sums shared stages once. Hybrid uses its actual elapsed engine call including conflicts,
ETA and explanations. Other arms exclude common snapshot setup and presentation.
Solver seconds sum native search wall times, excluding probes. These are shared-call estimates
for comparators, with no separate isolated latency experiment.""")
table('Arm Mean-s P95-s Solver-s',([k,p[k]['seconds']['mean'],p[k]['seconds']['p95'],p[k]['solver']['mean']] for k in arms))
table('Provider Eligible Verdict Solver Exact Mean-gap',([k,r['eligible'],r['verdict'],r['native'] if 'None' not in r['native'] else '-',r['exact'],r['gap']['mean']] for k,r in s['audit'].items()))
note(f"""Both three-call budgets were observed in {s['extra']['three_each']} cases, counting the shared CP solve once in each.
Hybrid fallback to a rule when CP was unavailable occurred {p['Hybrid']['fallback']} times.
The control includes no learned inference. Equal call caps allow unequal elapsed cost.

At seed 90582 the shared EDD hint probe returned HINT_REJECTED. Its precise cause is unavailable.
Both portfolios ran two searches in that case and Hybrid retained validated EDD. Standalone CP
has 599 cost observations and 600 timed attempts. All other methods have 600 complete costs.
Across 3,000 attempted solve paths there were 2,999 FEASIBLE outcomes, zero optimality proofs,
one unassessed attempt and zero invalid candidate verdicts. Mean gaps above 97% indicate weak lower
bounds. They do not measure distance to the unknown optimum.""")
figures(6,7)
note('### Family means in priority-seconds')
families=list(p['Hybrid']['families'])
table('Arm '+' '.join(families),([k,*[p[k]['families'].get(f) for f in families]] for k in arms))
figures(4,8)
note(r"""## Paired inference

Positive savings favor Hybrid. $\Delta_j=W_{comparator,j}-W_{hybrid,j}$.
Percent saving divides the mean paired difference by the comparator mean.
We resampled complete paired scenarios with replacement 4,000 times per contrast
(NumPy generator seed 42), taking marginal 2.5 and 97.5 percentiles of the mean.
Intervals pool families without stratification. The two-sided exact binomial sign test omits ties
and tests directional balance, a different estimand from mean savings.
Holm step-down adjustment controls family-wise testing over ten contrasts.
The intervals themselves are unadjusted. Wins and losses refer to Hybrid.""")
table('Comparator Wins Ties Losses Mean-delta Saving-% CI-low CI-high Sign-p Holm-p',
    ([k,r['w'],r['tie'],r['l'],r['delta'],r['pct'],r['low'],r['high'],f"{r['p']:.4g}",f"{r['holm']:.4g}"] for k,r in s['paired'].items()))
figures(9)
sel=p['Hybrid']['selection']
learned=sum(sel.get(k,0) for k in ('GNN','PPO','GNN-CP','PPO-CP'))
note(f"""### Selection and attribution

First choices were {fmt(sel)}. Learned or learned-assisted sources won {learned}/600
({learned/6:.2f}%). Relative to the minimum of the conventional portfolio and its first CP solve,
Hybrid improved strictly in {s['extra'].get('Hybrid',0)} cases and MultiHint in {s['extra'].get('MultiHint',0)}.
Hybrid includes EDD and the portfolio, so dominance over them is partly guaranteed by selection.
The matched control changes hint diversity and excludes the two raw learned plans. Its comparison
does not identify a causal learning effect or separate training from representation.
Both assisted arms in isolation had higher mean cost than EDD. Neither raw learned proposal
won outright. Hybrid used about {p['Hybrid']['seconds']['mean']/p['MultiHint']['seconds']['mean']:.2f} times the planning
time of MultiHint. Phase 11's precedence accuracy and Phase 12's action legality remain insufficient evidence of dispatch quality.""")
figures(10,11)
note('### Train-class outcomes\n\nMean delay in seconds. Classes have different routes and objective weights. The objective has no parity guarantee.')
classes=list(p['Hybrid']['classes'])
table('Class N '+' '.join(arms),([c,p['Hybrid']['classes'][c]['n'],*[p[k]['classes'][c]['mean'] for k in arms]] for c in classes))
note('Compared with EDD, Hybrid reduced mean delay for Express and Freight but increased it for Passenger and Rajdhani. Aggregate gains did not benefit every class.')
figures(12)


note(f"""## Realized simulation

The frozen subset 90000 through 90011 includes two scenarios per family. Each runs online EDD,
a fixed initial CP plan, and the same initial planner with at most one event-triggered replan.
The simulator uses Phase 9 settings (0.5 s per solve, 0.005 deterministic, 30 s episode watchdog).
No additional dwell, running or release noise was sampled. Each case runs once with native information
and once with a hidden 2,400 s track closure starting at a seed-specific second from 240 to 359.
The latter six also receive maintenance 60 s later through first onset + 3,000 s.
Only the simulator clock schedules future boundaries. Episode.boundary adds hidden effects at onset.
{v['prefix']}/36 matched event prefixes agreed strictly before first revelation.
These strategies do not execute the Phase 13 hybrid.

Delay and holding means include only completed episodes. Throughput uses completed trains
per elapsed simulated hour, including stalled runs when defined. Runtime includes event replay.
Class statistics in summary.json use completed journeys only.""")
table('Strategy Done/12 Trains/240 Unfinished W-mean W-median T-mean P95-s Max-s Hold-s Trains/h Runtime-s',
    ([k,r['status'].get('COMPLETED',0),r['completed'],r['unfinished'],r['weighted']['mean'],r['weighted']['median'],
      r['total']['mean'],r['delay']['p95'],r['delay']['maximum'],r['holding']['mean'],r['throughput']['mean'],
      r['seconds']['mean']] for k,r in sim.items()))
table('Strategy Status Native Replans Fallback Violations Exposures',
      ([k,r['status'],r['solver'],r['replans'],r['fallback'],r['violations'],r['exposures']] for k,r in sim.items()))
episodes=data('simulation')
for condition in ['Known','Hidden']:
    def costs(mode):
        return {r['seed']:r['weighted'] for r in episodes if r['method']==condition+' '+mode and r['status']=='COMPLETED'}
    a,b=costs('online'),costs('replan')
    diffs=[a[k]-b[k] for k in sorted(a.keys()&b.keys())]
    note(f"{condition} disruptions, replan versus online EDD over {len(diffs)} pairs. "
         f"{sum(d>0 for d in diffs)} wins, {diffs.count(0)} ties, {sum(d<0 for d in diffs)} losses. "
         f"Mean saving {sum(diffs)/len(diffs):,.1f} priority-seconds.")
note("""Ten hidden fixed schedules stalled with PLAN_WITHHELD and 200 unfinished train obligations.
There were no deadlocked or timed-out episodes. The two completed fixed cases are a selected subset.
No delay was imputed to unfinished journeys. This small matched study is descriptive.""")
figures(13,14)
note("""## Mandatory maintenance

Seeds 90000 through 90005 use the first six Phase 14 request templates on fresh scenarios.
Six bounded placements share the same requests and use cached identical windows.
Best is the minimum validated delay over sampled placements. The no-work reference is ineligible.
A sample minimum cannot prove global optimality. Costs can change under bounded search even when
a placement looks harmless.""")
table('Placement N Mean-W Median-W',([k,r['n'],r['mean'],r['median']] for k,r in s['maintenance'].items()))
table('Seed Required Fulfilled Best-W Delta-vs-reference',([r['seed'],r['required'],r['fulfilled'],r['weighted'],r['additional_weighted']] for r in data('work') if r['method']=='best'))
note('The sample best even beats the bounded no-work reference on average. This reflects different search trajectories. It cannot establish a benefit from imposing restrictions.')
figures(15)
note(f"""## Verification and scope

Rebuilt {v['n']} initial snapshots from deterministic journals and checked manifest binding.
Revalidated {v['options']} returned hybrid options against trusted inputs, matching validation IDs and costs.
On each first option the missing-train probe yielded {fmt(v['corrupt'])} and the stale binding probe
yielded {fmt(v['stale'])}. Replayed {v['events']} simulator journals to their final fingerprints.
Revalidated {v['maintenance']} returned work schedules and {v['work']} request occurrences across options,
including duration, bounds, capacity and resource restrictions. Occurrences include repeated requests in alternatives.

Backend regression result was {qa['pytest']}. The two dependency warnings concern Starlette and PyTorch Geometric.
The suite includes Phase 15 concurrent append, tampering, rollback, historical replay and checkpoint checks.
Figure 16 uses the archived Phase 15 benchmark. Figure 17 uses the verification record and this regression log.
The guard checks, console gateway and decision routes keep actions within synthetic planning, simulation and record keeping.
No railway command adapter or physical actuation pathway was identified. Hash chains assume trusted external references.
The database and both sidecars matched backup bytes and 2,271 historical artifact hashes matched.

Frontend lint returned zero errors with 40 existing Oxlint warnings. See the [verification record](VERIFICATION.md)
and [analytics capture](screens17/08-analytics.png) for browser and build evidence.""")
figures(16,17,18)
note(r"""## Reproduction

Use a fresh working copy with the pinned environments and historical experiments.
Keep freeze.json and immutable manifests. For a new timing replication use a separate output copy
without the case, pilot, simulation, maintenance and check folders. Never replace published evidence.
In an existing run, the study skips recorded seeds, including recorded errors.
The verification command resumes persisted checks. Assertions must be enabled.
Use Windows PowerShell from backend, Python 3.12.6 and the existing frontend environment.

~~~powershell
$py = ".\.venv312\Scripts\python.exe"
& $py -m experiments.phase17.study freeze
& $py -m experiments.phase17.study pilot 1
& $py -m experiments.phase17.protocol previous
& $py -m experiments.phase17.protocol audit
& $py -m experiments.phase17.supplement
& $py -u -m experiments.phase17.study cases 5
& $py -u -m experiments.phase17.study sim 1
& $py -u -m experiments.phase17.study maintenance 1
& $py -u -m experiments.phase17.verify
& $py -m experiments.phase17.aggregate
& $py -m pytest -q --tb=short
Push-Location ../frontend
npm.cmd run lint
npm.cmd run build
Pop-Location
& $py -m experiments.phase17.browser
# qa reads the archived Windows PowerShell Tee-Object logs
& $py -m experiments.phase17.qa
& $py -m experiments.phase17.charts
& $py -m experiments.phase17.report
& $py -m experiments.phase17.seal ../../phase14-backup/backend --seal
~~~

The last command requires the local protected pre-existing backup. It reads bytes only.
Compare the supplied artifact_checksums.json before generating a fresh manifest in a replication copy.
Timings, wall-limit outcomes and browser captures can vary. The published QA record is specific to this run.

[Evidence folder](../backend/experiments/phase17/) contains compressed per-seed inputs to analysis,
planning, attempts, simulation, journeys, work and verification tables in JSON and CSV,
the [summary](../backend/experiments/phase17/summary.json), [exception register](../backend/experiments/phase17/exceptions.json)
and [checksums](../backend/experiments/phase17/artifact_checksums.json).
The console imports the small derived analytics.json at build time.

All results concern synthetic timetables on a shared modeled network. Selection, finite solver bounds,
small simulation and maintenance subsets, absent crew and worksite constraints, and lack of field calibration
limit interpretation. There is no certification, field performance estimate or authority to control infrastructure.""")
(D.parents[2]/'docs/FINAL_EVALUATION.md').write_text('\n'.join(lines),encoding='utf8')

