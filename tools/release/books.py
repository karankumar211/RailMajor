"""Compile local evidence into three Word manuscripts."""
from pathlib import Path
import re,json,textwrap
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from PIL import Image,ImageDraw,ImageFont
D=Path('docs')
E=Path('backend/experiments')
T=Path('../release-work')
T.mkdir(exist_ok=True)
out=D/'academic'
ink='132E25'
green='30644F'
gold='87532F'
def elem(k,**attrs):
    tag=OxmlElement('w:'+k)
    for a,v in attrs.items():tag.set(qn('w:'+a),str(v))
    return tag
def field(p,cmd):p._p.append(elem('fldSimple',instr=cmd))
def clean(t):
    t=re.sub(r'!?\[([^\]]+)\]\([^)]+\)',r'\1',t)
    t=re.sub(r'[*$'+chr(96)+r']','',t)
    for a,b in {'\\Delta':'Δ','\\qquad':'   ','\\sum':'Σ','\\max':'max','\\min':'min','\\ge':'≥','\\le':'≤','\\in ':' ∈ ','\\times':'×','\\cdot':'·','\\gamma':'γ','\\alpha':'α','\\pi':'π','\\epsilon':'ε','\\left':'','\\right':'','\\text':'','\\operatorname':''}.items():t=t.replace(a,b)
    return t.strip()
def para(t):
    for line in t.strip().split('\n'):
        if line.strip():doc.add_paragraph(line.strip())
def title(t):doc.add_heading(t,1)
def sub(t):doc.add_heading(t,2)
def ref(t):doc.add_paragraph(t,'Source')
def table(label,rows,widths=None):
    global nt
    nt+=1
    doc.add_paragraph(f'Table {nt}   {label}','Data title')
    n=len(rows[0])
    t=doc.add_table(rows=0,cols=n)
    t.autofit=False
    widths=widths or [1]*n
    for c,w in zip(t.columns,widths):c.width=Inches(6.5*w/sum(widths))
    for i,row in enumerate(rows):
        tr=t.add_row()
        tr._tr.get_or_add_trPr().append(elem('cantSplit'))
        if not i:tr._tr.get_or_add_trPr().append(elem('tblHeader'))
        for j,(c,txt) in enumerate(zip(tr.cells,row)):
            c.width=t.columns[j].width
            c._tc.get_or_add_tcPr().append(elem('shd',fill=ink if not i else ('EAF1EC' if i%2 else 'F8F7F2')))
            p=c.paragraphs[0]
            p.paragraph_format.space_before=Pt(3)
            p.paragraph_format.space_after=Pt(3)
            p.paragraph_format.line_spacing=1
            r=p.add_run(re.sub(r'([/_-])',r'\1'+chr(8203),str(txt)))
            r.font.size=Pt(9 if n<6 else 8)
            r.font.color.rgb=RGBColor.from_string('FFFFFF' if not i else ink)
            r.bold=not i
    doc.add_paragraph().paragraph_format.line_spacing=Pt(2)
def fig(path,label):
    global nf
    nf+=1
    with Image.open(path) as im:w,h=im.size
    p=doc.add_paragraph()
    p.alignment=1
    p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(path),width=Inches(min(6.5,6.3*w/h)))
    doc.add_paragraph(f'Figure {nf}   {label}','Plate title')
def chart(n):
    f=next((E/'phase17/charts').glob(f'{n:02}-*.png'))
    fig(f,'Phase 17  /  '+f.stem[3:].replace('-',' ')+'  ·  '+f.name)
def begin(name,subtitle):
    global doc,nf,nt
    doc=Document()
    nf=nt=0
    sec=doc.sections[0]
    sec.page_width=Inches(8.27)
    sec.page_height=Inches(11.69)
    sec.left_margin=sec.right_margin=Inches(.85)
    sec.top_margin=sec.bottom_margin=Inches(.9)
    sec.different_first_page_header_footer=True
    doc.core_properties.author='RailOpt AI'
    doc.core_properties.title=name
    for k,size,col in [('Normal',10.8,ink),('Heading 1',21,ink),('Heading 2',15,green),('Heading 3',12,gold),('Data title',10,gold),('Plate title',10,green),('Source',9,green)]:
        s=doc.styles[k] if k in doc.styles else doc.styles.add_style(k,WD_STYLE_TYPE.PARAGRAPH)
        s.font.name='Calibri'
        s.font.size=Pt(size)
        s.font.color.rgb=RGBColor.from_string(col)
        s.font.bold=k not in ('Normal','Source')
        s.paragraph_format.space_after=Pt(7)
        s.paragraph_format.line_spacing=1.12
        s.paragraph_format.keep_with_next=k in ('Data title','Source','Heading 1','Heading 2','Heading 3')
        if k=='Heading 1':s.paragraph_format.page_break_before=True
    sec.header.paragraphs[0].add_run('RAILOPT AI     /     RAILWAY OPERATIONS RESEARCH                                         18     •     FINAL').font.size=Pt(9)
    ft=sec.footer.paragraphs[0]
    ft.add_run('SYNTHETIC STUDY     /     ADVISORY USE ONLY                                                         ').font.size=Pt(9)
    field(ft,'PAGE')
    p=doc.add_paragraph('B.TECH   /   COMPUTER SCIENCE                                          MAJOR PROJECT','Source')
    p.paragraph_format.space_after=Pt(78)
    doc.add_paragraph(name,'Title')
    para(subtitle)
    doc.add_picture('docs/screens18/01-dashboard.png',width=Inches(6.25))
    para('Final research edition   •   December 2026\nSynthetic scenarios only. Human review is required for every decision.')
def indices(full):
    for k,code in [('Contents',r'TOC \o "1-1" \h \z'),('List of figures',r'TOC \t "Plate title,1" \h \z'),('List of tables',r'TOC \t "Data title,1" \h \z')][:3 if full else 1]:
        p=doc.add_paragraph(k,'Title')
        p.paragraph_format.page_break_before=True
        field(doc.add_paragraph(),code)
def include(key,limit=99999):
    source=D/(key+'.md')
    ref('Evidence   /   docs/'+source.name)
    raw=source.read_text('utf-8-sig')
    raw=re.sub(r'(?ms)^([~' +chr(96)+r']{3}).*?^\1.*?$','',raw)
    lines=raw.splitlines()
    i=0
    last=key.replace('_',' ').title()
    while i<len(lines) and i<limit:
        line=lines[i].strip()
        i+=1
        if line.startswith('|'):
            group=[line]
            while i<len(lines) and lines[i].strip().startswith('|'):
                group.append(lines[i].strip());i+=1
            rows=[[clean(c) for c in r.strip('|').split('|')] for r in group if not re.fullmatch(r'[ |:-]+',r)]
            if len(rows)<2:continue
            n=len(rows[0])
            if any(len(r)!=n for r in rows):continue
            for j in range(1,n,5):
                data=[[r[0]]+r[j:j+5] for r in rows]
                w=[min(38,max(10,max(len(c) for c in col))) for col in zip(*data)]
                table(last+(' · continued' if j>1 else ''),data,w)
            continue
        if line.startswith('#'):
            last=clean(line.lstrip('#'))
            doc.add_heading(last,2 if line.startswith('# ') else 3)
        elif line and not line.startswith(('![','[Figure','---','[!','~~~','<')) and clean(line):
            if key=='FINAL_EVALUATION' and ('reproduction' in line.lower() or 'last command' in line.lower()):continue
            if '\\frac' in line or '\\begin' in line:continue
            para(clean(line))
def diagram(label,rows):
    im=Image.new('RGB',(1620,140*len(rows)+30),'#F6F3EA')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/calibri.ttf',30)
    for i,line in enumerate(rows):
        nodes=line.split('|')
        dx=1590/len(nodes)
        for j,node in enumerate(nodes):
            x=15+j*dx
            y=15+i*140
            draw.rectangle((x,y,x+dx-52,y+115),fill='#'+(green if j%2 else ink))
            draw.multiline_text((x+(dx-52)/2,y+57),textwrap.fill(node,int((dx-66)/16)),font=font,fill='white',anchor='mm',align='center')
            if j<len(nodes)-1:
                draw.line((x+dx-52,y+57,x+dx-10,y+57),fill='#87532F',width=5)
                draw.polygon([(x+dx-18,y+43),(x+dx-18,y+71),(x+dx,y+57)],fill='#87532F')
    f=T/f'diagram{nf}.png'
    im.save(f)
    fig(f,label)


def intro():
    para("""Imagine an express and a freight train waiting at opposite ends of a single track. Both request it at second 300. A four-minute crossing starting now would occupy [300, 540). A second train cannot enter at 420. Delaying it to 540 removes that overlap, but a headway, a full receiving station or an upcoming closure can still rule out that choice. This is a teaching example, separate from all measurements.
A controller needs to compare sequences, holding locations and onward capacity. A crossing lets opposing trains meet at a suitable location. An overtake changes order by using available parallel capacity. A platform assignment determines where a train can wait. These choices interact because a held train continues to consume space. The project models the choices permitted by its supplied routes and resources.
The central question is whether selecting from independently checked schedules can reduce weighted arrival delay while preserving every train obligation. A complete answer includes the cost of generating alternatives, the conditions under which the system withholds them and the outcomes when the initial plan encounters new information.""")
    sub('A worked comparison')
    table('Illustrative delay accounting in seconds',[['Option','Express delay × 4','Freight delay × 1','Total delay','Weighted delay'],['Express first','0 × 4','300 × 1','300','300'],['Freight first','100 × 4','0 × 1','100','400']])
    para('The first option wins under the chosen objective despite higher total delay. Neither row establishes feasibility. A candidate must also contain its route, track visits and full resource times. This small example explains why we publish class outcomes and total seconds alongside the objective.')
    sub('Authority and existing system')
    para('The initial repository stored operational-looking records and proposed local holds. The Phase 0 inspection found that 48 of 148 first choices retained the original overlap on one seed. This motivated independent whole-plan checks. The final workflow rebases each proposal on a specific synthetic snapshot. A recorded controller decision creates evidence. No accepted option transmits a movement authority or alters a physical device.')
    ref('Historical diagnostics   /   docs/AUDIT_FINDINGS.md')
    diagram('Use cases and authority boundaries',['Controller|Inspect twin|Compare validated options|Record review','Researcher|Freeze protocol|Compare matched cases|Report uncertainty','Reviewer|Verify checkpoint|Replay snapshot|Inspect evidence'])
def literature():
    title('Literature review and research gap')
    para("""Cacchiani and colleagues [1] review recovery models for railway disruptions. Their separation of timetable recovery from rolling-stock and crew decisions motivates a precise scope here. Our model schedules trains on specified infrastructure and does not construct vehicle or crew rosters. A solver objective is meaningful only within these boundaries.
Chen and Guestrin [2] describe scalable tree boosting. Residual learning makes a useful comparison with physically bounded predictions because it asks what error remains after known running constraints are applied. RailOpt compares candidate regressors on separate scenarios. Its selected estimator is a residual random forest.
Relational graph convolution [3] permits different transforms for different edge relations. Graph attention [4] instead learns how much influence to assign to neighboring inputs. RailOpt compares these ideas on observable resource graphs. A pair label supplied by a bounded schedule can be one of several plausible orders. A correct pair prediction does not certify a globally consistent timetable.
Proximal policy optimization [5] updates a policy with a constrained surrogate. Invalid-action masking [6] removes unavailable choices before sampling. The distinction matters in dispatch. A policy can always choose an allowed action while systematically delaying expensive trains. The simulator therefore evaluates the final outcome independently of masking.
The project addresses an evaluation gap within its own experimental setting. Does adding learned hints still help when a conventional controller gets the same number of solver opportunities? Do nominal gains survive unexpected events? The first question is studied by the multi-hint control. The second is examined for a separate family of execution policies, so no claim of realized hybrid improvement follows.""")
def refs():
    title('References and evidence provenance')
    for i,x in enumerate(['V. Cacchiani et al. (2014). An overview of recovery models for real-time railway rescheduling. Transportation Research Part B, 63, 15–37. https://doi.org/10.1016/j.trb.2014.01.009','T. Chen and C. Guestrin (2016). XGBoost: A Scalable Tree Boosting System. https://arxiv.org/abs/1603.02754','M. Schlichtkrull et al. (2018). Modeling Relational Data with Graph Convolutional Networks. https://arxiv.org/abs/1703.06103','P. Veličković et al. (2018). Graph Attention Networks. https://arxiv.org/abs/1710.10903','J. Schulman et al. (2017). Proximal Policy Optimization Algorithms. https://arxiv.org/abs/1707.06347','S. Huang and S. Ontañón (2020). A Closer Look at Invalid Action Masking in Policy Gradient Algorithms. https://arxiv.org/abs/2006.14171'],1):para(f'[{i}]  {x}')
    para('Primary evidence comes from the RailOpt AI repository. Paths introduced by Evidence identify the archived technical sections used in this edition. Historical present-tense statements refer to the phase in which they were recorded. Final outcomes take precedence for the current system. Development and final estimates must remain separate.')
def requirements():
    title('Requirements and feasibility')
    table('Traceability of design requirements',[['Requirement','Engineering response','Verification'],['Reconstruct traffic','Replay accepted events with version checks','Match regenerated snapshot digests'],['Compare alternatives','Evaluate the same roster and horizon','Check complete arrivals and compute delay'],['Protect the decision','Authenticate identity and repeat validation','Reject missing trains and stale versions'],['Support disruptions','Simulate future revelation and record stops','Compare pre-revelation histories'],['Respect mandatory work','Branch from immutable inputs','Reconstruct every work interval'],['Enable scrutiny','Store evidence with linked hashes','Replay and test altered copies'],['Remain responsive','Bound solves and separate heavy experiments','Report runtimes and unavailable outputs']],[2,3,3])
    para('Technical feasibility follows from a CPU-only study on Windows and an integrated local server. The five-process planning batch took 1,026 s. A single request can still take several seconds. Engineering feasibility for a classroom demonstration does not imply a guaranteed latency under network-scale loads.')
    para('The local database reduces setup and administration. Its single-writer model and full-chain checks limit concurrent growth. A workstation and local storage suffice for the demonstrated workflow. No cost, revenue, accident prevention or passenger benefit estimate can be inferred from this study.')
    sub('Experimental method')
    para('Compare like with like. Create one scenario and trusted policy per seed, initialize the twin, lock inputs and limits, then evaluate all arms. Keep the complete eligible set and the failure register. Recompute delay after validation. Pair differences at the scenario level because trains share resources. Evaluate execution separately using a predeclared subset.')
def tech():
    table('Tool choices and responsibilities',[['Tool','Why this project uses it']]+[l.split('|') for l in """React|Render controller views from server responses and reuse tables and controls across scenarios.
Vite|Bundle the interface and load measured evidence at build time.
FastAPI|Route typed HTTP requests, enforce dependencies and expose OpenAPI definitions.
SQLite|Store the local journal and decisions transactionally in a portable file.
SQLAlchemy|Map records and implement transactions without embedding database details in the UI.
Alembic|Upgrade the application and decision schemas through explicit revision histories.
NetworkX|Represent parallel conflicts and single or multiple train incidence edges.
OR-Tools CP-SAT|Search discrete orders, intervals and platform choices while tracking bounds.
SimPy|Advance a virtual clock through events and resource contention without waiting in wall time.
Scikit-learn|Fit and compare regression baselines and the selected residual forest.
XGBoost|Evaluate boosted trees as a competing model family in regression research.
PyTorch|Optimize tensor-based models and store learned weights for repeat inference.
PyTorch Geometric|Aggregate messages over train and resource nodes with graph layers.
Gymnasium|Define reset, observation, action and episode-end contracts for dispatch learning.
Stable-Baselines3|Provide the policy training framework and optimizer machinery.
MaskablePPO|Use sb3-contrib to sample from the current allowed dispatch requests.
SHA-256|Bind canonical event bytes to previous records and check saved artifact identity.
Git|Record source and evidence changes while excluding local state and credentials.
GitHub|Provide a shared branch for team review and reproducible checkout.""".splitlines()],[1,3])
def architecture():
    chart(1)
    diagram('Component flow · console16/gateway.py and hybrid/engine.py',['React workspace|Bearer request|Gateway|Domain service','Scenario and policy|Replay journal|Snapshot|Conflict projection','Five policies|Solver hints|Candidate plans|Independent checks','Valid distinct plans|Delay ranking|Up to three|Controller review'])
    diagram('Sequence · authenticated decision and replay',['1  Browser|Request options|Read version|Generate evidence','2  Server|Record display|Return option IDs|Show costs','3  Controller|Select option|Check identity|Reload snapshot','4  Service|Check freshness|Revalidate|Append or reject','5  Reviewer|Read checkpoint|Verify chain|Replay evidence'])
    diagram('Train lifecycle · app/services/twin/reducer.py',['Not released|Release|Waiting|Enter block','Running|Exit block|Dwelling|Enter next block','Destination dwell|Complete|Platform released|Completed','Waiting or dwelling|Start hold|End hold|Resume lifecycle'])
    diagram('Logical ER view · identifiers follow the arrows from parent to child',['scenario_records|scenario_items','scenario_records|twin_heads|twin_events','stations|block_sections or platforms','trains|train_movements or schedules','conflicts|recommendations|controller_decisions','decision_events[n-1]|Previous digest|decision_events[n]'])
    para('The final row represents a logical hash link. The Phase 15 ledger is separate from legacy controller_decisions. A scenario owns the journal through its head. See the schema catalogue for columns and foreign keys.')
    diagram('Resource and learning views · conflict graph and graph_learning',['Train A|Block B|Train C','Train A|Conflict identity|Train C','Typed nodes|Relation messages|Pair head|Order probability','Teacher solve|Validated visits|Pair labels|Training only'])
    para('In the first row the trains request the same resource. In the second they share conflict evidence. In the third, features available before dispatch drive the encoder. The final row belongs to offline supervision. Keeping these representations separate prevents completed teacher outcomes from entering inference features.')
def api():
    title('Interface and storage catalogue')
    data=json.loads((D/'catalog.json').read_bytes())
    para('Read the gateway first. The static mount /assets serves bundled files. Unmatched paths fall through to the core mount at /. Core routes with the same path can be shadowed. Framework documentation and both /api and /api/v1 aliases are listed. WS denotes WebSocket. HTTP paths are relative to http://127.0.0.1:8016.')
    table('Gateway and core routes · tools/release/catalog.py',[['Owner','Verb','Path','Handler or schema summary']]+data['routes'],[1,1,3.8,3])
    table('ORM and separate ledger schema',[['Table','Columns','Foreign targets']]+data['schema']+[['decision_events','sequence, token, body, previous, current','Hash link only']],[1.6,4,2])
    include('CONSOLE_API')
def algorithm():
    title('Algorithm notebook')
    for item in """Scenario generation|app/services/enrichment.py|Seed + family → construct trains and resources → derive policy → canonicalize → fingerprint.|Removing identifiers from comparison axes helps detect reused operational inputs.
Twin reduction|app/services/twin/reducer.py|Begin at initialization → check event version and time → apply one transition → rebuild occupancy → fingerprint.|An invalid transition must leave the old snapshot intact.
Conflict sweep|app/services/conflicts/detector.py|Project occupations → group by resource → compare active intervals and clearance → emit evidence → build graph.|For half-open intervals overlap is max(a,c) < min(b,d). Capacity requires counting simultaneous demand.
Conventional portfolio|app/services/dispatch/dispatcher.py|For each policy rank ready requests → attempt admissible uses → advance to next event → validate complete roster → retain least W.|Changing priority changes sequence without granting a resource automatically.
CP scheduling|app/services/optimization/service.py|Build visit variables → bind choices and capacity → minimize weighted tardiness → check native status → extract → independently validate.|At each mandatory station visit Σ x = 1. The end of one visit is the start of the next.
Independent check|app/services/validation/validator.py|Bind inputs → verify movement and coverage → rebuild resource intervals → evaluate rules → recalculate costs.|Only a fully bound VALID plan can progress. Indeterminate evidence is insufficient.
Simulation|simulation/service.py|Schedule next event → reveal current changes → release resources → consider requests → monitor progress → stop or repeat.|Report unfinished trains before comparing costs. Throughput equals 3600 times completions divided by elapsed simulated seconds.
ETA|prediction/|Take entry features → estimate residual → combine with physical floor → attach calibrated interval.|MAE = Σ absolute prediction errors / count. Squaring errors in RMSE gives more weight to large misses.
Graph model|graph_learning/|Encode nodes and relations → aggregate neighboring messages → score ordered pair → return preference.|A score estimates teacher ordering. Pair accuracy equals matching labelled pairs divided by evaluated pairs.
Masked PPO|railway_rl/environment.py|Build queue features → mask unavailable requests → sample an action → advance simulator → accrue negative cost increment.|Reward = −(new accrued W − previous accrued W) / 100000. With unit discount the increments telescope.
Hybrid|hybrid/engine.py|Generate base and assisted candidates → reject incomplete or stale plans → deduplicate schedule identities → sort by W → take three.|Tie order is fixed. Return an explicit empty outcome if no plan qualifies.
Maintenance|maintenance/planner.py|Generate placements → derive closure branch → solve trains → check each request and schedule → rank unique valid windows.|For earliest a, duration d and latest b require a ≤ start ≤ b − d.
Decision chain|decision_audit/ledger.py|Serialize writer → resolve idempotency token → read previous digest → hash canonical record → insert → commit.|Digest n = SHA-256 of canonical [n, token, previous, body]. Verification checks order and checkpoint consistency.""".splitlines():
        name,path,steps,rule=item.split('|')
        sub(name);ref('backend/'+path);para(steps+'\n'+rule)


def modules(deep=False):
    for section,base,extra in [
        ('Scenario contracts and the digital twin','SCENARIO_SCHEMA DIGITAL_TWIN STATE_MACHINE','DOMAIN_CONTRACTS EVENT_CONTRACTS STATE_REPLAY'),
        ('Conflict detection and independent verification','CONFLICT_ENGINE CONFLICT_GRAPH INDEPENDENT_VALIDATOR','CONFLICT_TAXONOMY OCCUPATION_PROJECTION VALIDATION_INTEGRITY OPERATIONAL_CONSTRAINTS'),
        ('Dispatch and mathematical formulation','DISPATCH_POLICIES CP_SAT_MATHEMATICAL_MODEL OPTIMIZATION_STATUS_AND_FALLBACK','BASELINE_DISPATCHER OPTIMIZATION_CONSTRAINTS MODEL_STRENGTHENING RESOURCE_RESERVATION'),
        ('Discrete-event execution','SIMULATION_ARCHITECTURE SIMULATION_REPLANNING SIMULATION_DEADLOCK_HANDLING','SIMULATION_EVENT_CONTRACTS SIMULATION_RUNTIME_VALIDATION SIMULATION_RESOURCE_MANAGEMENT'),
        ('Datasets, preprocessing and arrival prediction','ML_DATASET_PARTITIONS FEATURE_ENGINEERING REGRESSION_ARCHITECTURE PREDICTION_UNCERTAINTY','ML_DATASET_SCHEMA TARGET_CONSTRUCTION REGRESSION_MODEL_SELECTION ML_LEAKAGE_PREVENTION'),
        ('Learning precedence on graphs','GNN_ARCHITECTURE GNN_DATASET_PARTITIONS CP_SAT_TEACHER_GENERATION GRAPH_FEATURE_ENGINEERING','GNN_CALIBRATION GNN_LEAKAGE_PREVENTION TEACHER_LABEL_QUALITY'),
        ('Reinforcement learning and action masks','RL_ENVIRONMENT RL_ACTION_MASK RL_TRAINING','RL_ARCHITECTURE RL_LIMITATIONS'),
        ('Hybrid ranking and window optimization','HYBRID_ARCHITECTURE MAINTENANCE_ARCHITECTURE','HYBRID_API MAINTENANCE_API'),
        ('Audit integrity and replay','AUDIT_ARCHITECTURE','AUDIT_API')]:
        if friend:sub(section)
        else:title(section)
        for k in (base+' '+(extra if deep else '')).split():include(k)
        if 'masks' in section:para('Accrued cost C(t) uses actual arrival for completed trains and the current clock otherwise. Each decision returns the negative change in C divided by 100000. The first step includes existing tardiness. See docs/RL_REWARD.md.')
def history():
    ref('Sources   /   PROGRESS.md, docs/VERIFICATION.md and docs/AUDIT_FINDINGS.md. Counts refer to the full regression suite at that milestone unless stated.')
    stages=[clean(x.split('|')[2]) for x in (D/'ROADMAP.md').read_text('utf8').splitlines() if re.match(r'^\| \d',x)]
    stages[-1]='Organization, academic documentation and release'
    counts=['17 functions across five scripts',27,62,92,144,209,290,362,387,456,483,508,528,547,576,593,606,606,606,606]
    observations="""One local repair could leave downstream overlap. Reproduction on seed 42 motivated whole-plan validation. Historical checkpoint claims could not be treated as independent test counts.
A fresh schema lacked tables required by an alteration. Empty-store initialization and isolated upgrade tests protected existing records. Legacy histories still require review.
Generation needed stable identity. Canonical resource IDs, directed travel and integer time made fingerprints comparable. Repeatability does not prove feasibility.
Mutable positions risked inconsistent reads. Replaying versioned events established one state per prefix. This mechanism represents modeled observations only.
A sort-key collision could hide distinct evidence. Including full occupation identity stabilized ordering. Projected conflicts remain conditional.
Comparing an algorithm with itself risks common errors. Reconstructing occupations and arrivals independently made uncertain evidence explicit. The validator covers modeled constraints.
Different policies needed comparable inputs. A shared calendar and ranking keys separated feasibility from order. Greedy dispatch can miss better sequences.
Local ordering misses downstream costs. Integer visit times, optional tracks and a weighted objective couple the plan. A time limit can leave an open bound.
Benchmarking exposed the cost of search. Tighter visit domains and paired measurements improved interpretability. Bounded incumbents still need separate validation.
Plans can fail after a surprise. Event-based resource admission and replay distinguish a withheld plan from a wait cycle. Simulated dynamics depend on modeled events.
Information from future visits would leak. Entry-time features and scenario partitions isolated evaluation. The chosen forest reached 6.682 s locked MAE on synthetic movements.
Pair labels came from validated bounded schedules. Graph inference achieved 92.92% precedence accuracy but weaker schedules. Phase 11 remains partially accepted.
Illegal choices required a mask over current requests. Zero illegal selections coexisted with 8.04% higher weighted delay than EDD. The observation is partial.
Different proposals needed a common gate. Independent checks and distinct schedule ranking reduced mean weighted delay by 2.97% versus EDD on 36 development scenarios. Selection contributes to the gain.
Mandatory closures could conflict. Search over bounded windows retained durations and checked independent feasibility. Bounded search averaged 539587.13 priority-seconds on 24 cases.
Mutable histories would undermine replay. A serialized chain retained 1200 unique benchmark records. An external trusted checkpoint is needed to detect truncation.
Multiple server entry points complicated review. A gateway assembled typed services under one local origin. The seeded demonstration uses separate storage.
Operational screens needed clearer navigation. Responsive layouts and accessible motion preserved the service contracts. Browser measurements are machine-specific.
A locked comparison required fair budgets. The 600 matched inputs showed a 3.06% hybrid gain over EDD. Fixed execution stalled ten times on hidden disruptions.
Moving frozen paths threatened reproducibility. Logical separation, explicit Git exclusions and byte checks protected evidence. Local Chrome and the backend suite passed. Publication status is tracked in Git.""".splitlines()
    assert len(stages)==len(observations)==len(counts)
    for i,(a,b,c) in enumerate(zip(stages,counts,observations)):
        sub('Phase '+str(i if i<=16 else '16.1' if i==17 else i-1)+'   /   '+a)
        para(c+'  Verification recorded '+str(b)+(' passed.' if i else '.'))
def screens():
    para('The public homepage hands off to authentication. The React workspace under frontend/src/desk requests scenario data from console16/gateway.py. Review actions send identifiers and version evidence. The server retrieves policy, validates again and records the authenticated identity. Stale responses require a refresh. FinalStudy.jsx imports the small Phase 17 analytics file. Historical evidence remains separate from operational state.')
    for f,caption in [('00-home','Public project overview'),('01-dashboard','Rolling snapshot and resource schematic'),('02-conflicts','Conflict evidence and affected resources'),('03-recommendations','Comparison and controller review'),('04-simulation','Temporary execution trial'),('05-predictions','Observed entries and prediction evidence'),('06-maintenance','Mandatory work options'),('07-audit','Chain inspection and decision replay'),('08-analytics','Final assessed planning results'),('08-realized','Realized completion across strategies')]:
        fig(D/'screens18'/(f+'.png'),caption+'  /  '+f+'.png')
def studies(deep):
    for name,keys in [('Development verification','CONFLICT_BENCHMARK VALIDATION_BENCHMARK BASELINE_BENCHMARK'),('Scheduling and simulation studies','OPTIMIZATION_BENCHMARK_RESULTS SIMULATION_BENCHMARK'),('Prediction and learning studies','REGRESSION_BENCHMARK GNN_BENCHMARK GNN_SCHEDULING_EXPERIMENT RL_BENCHMARK'),('Selection, maintenance and audit studies','HYBRID_BENCHMARK MAINTENANCE_BENCHMARK AUDIT_REPORT')]:
        if friend:sub(name)
        else:title(name)
        para('Development evidence only. The following metrics belong to their original studies and partitions. Tables preserve the source units and sample definitions.')
        for k in keys.split():include(k)
    if deep:include('FAIRNESS_ANALYSIS')
    title('Locked evaluation   /   600 scenarios')
    include('FINAL_EVALUATION')
    title('Figures   /   matched comparisons and verification')
    for n in range(2,19):chart(n)
def finish():
    title('Discussion, limitations and conclusion')
    para("""The study supports using the hybrid as a way to propose several checked alternatives for human review. EDD remained the most frequent first choice. The two learned solvers were weaker than EDD on their own, yet they supplied the winning option on 216 snapshots. An ensemble can exploit complementary failures without making an individual learner reliable.
Selection cannot worsen the objective against an eligible member if all costs are evaluated consistently. Accordingly, the EDD comparison is a measure of the value of the entire search procedure. The multi-hint comparison controls the number of opportunities more closely. Inference, proposal diversity and shared preprocessing still differ. The confidence intervals do not establish causation.
The practical cost was higher latency. Hybrid averaged 6.74 s per snapshot, compared with 4.08 s for the multi-hint control. Conflict enumeration grows with competing pairs and timed visits, while platform alternatives add Boolean decisions. Increasing traffic density can also limit feasible dispatch orders. The locked roster size cannot support extrapolation to a national network.
A useful extension would vary topology, route alternatives and service priorities on a newly reserved dataset, investigate class-sensitive objectives and compare all methods under identical elapsed time. Further work should examine noisy observations, workforce and possession constraints and independent operational review before any field interpretation.
The defensible conclusion is narrow. In this synthetic study the frozen combination reduced mean assessed weighted delay while preserving independent checks and human decision authority. Physical railway safety and real-world performance remain unestablished.""")
    include('RESEARCH_LIMITATIONS')
def glossary():
    table('Abbreviations and notation',[['Term','Meaning']]+[x.split('|') for x in """DSS|Decision support system
API|Application programming interface
ORM|Object-relational mapping
JWT|JSON Web Token
CP-SAT|Constraint programming solver using satisfiability techniques
EDD|Earliest due date
FCFS|First come, first served
ETA|Estimated time of arrival
GNN|Graph neural network
PPO|Proximal policy optimization
MAE|Mean absolute error
RMSE|Root mean squared error
P95|95th percentile
W|Sum of priority weight × nonnegative arrival delay
T|Sum of nonnegative arrival delay in train-seconds
CI|Confidence interval
SHA-256|256-bit Secure Hash Algorithm digest
Roster|All train obligations in the snapshot
Headway|Required time separation for applicable movements
Dwell|Time spent at a station
Incumbent|Best feasible schedule available during search
Hint|Suggested values supplied to a solver
Fingerprint|Digest binding evidence to a specific input
Replay|Reconstruction by processing a recorded event sequence""".splitlines()],[1,3])
def commands():
    title('Appendix   /   local execution and reproduction')
    para('Use Windows PowerShell in a fresh clone. The following commands assume Python 3.12 x64, Node 24 and Chrome. The launcher initializes both schema histories in .console16/development.sqlite. Never target the historical store.')
    for path in [Path('README.md'),D/'FINAL_EVALUATION.md']:
        for block in re.findall(r'~~~powershell\n(.*?)~~~',path.read_text('utf-8-sig'),re.S):
            if 'phase17.study' in block:sub('Reproduction in an isolated evidence copy')
            elif 'pytest' in block:sub('Tests after stopping the launcher')
            else:sub('First launch')
            for l in block.strip().splitlines():
                p=doc.add_paragraph()
                r=p.add_run(l)
                r.font.name='Consolas'
                r.font.size=Pt(8)
                p.paragraph_format.space_after=Pt(2)
    para('The historical seal command requires the private reference backup and should only run in a replication copy. Do not regenerate an official manifest in place. To inspect the supplied evidence compare SHA-256 bytes with artifact_checksums.json. The QA helper consumes archived logs. See docs/FINAL_EVALUATION.md for checkpoint reuse and timing caveats.')
    include('REPOSITORY')


def save(name):
    print(name,nf,nt,flush=True)
    doc.save(T/('RailOpt_AI_'+name+'.docx'))
friend=False
begin('RailOpt AI','Complete project report   /   Bachelor of Technology in Computer Science\nDigital twin–assisted railway traffic scheduling with independent plan validation')
title('Abstract')
para("""RailOpt AI examines how conventional railway dispatch, bounded constraint optimization and learned sequence proposals can share an independently checked decision process. The system reconstructs synthetic traffic from versioned events, detects competing resource claims, compares candidate timetables and presents up to three distinct options to a human controller.
Across 600 held-out scenarios, the hybrid produced 532,249.98 mean priority-seconds, a 3.06% reduction against earliest due date and 1.43% against a conventional multi-hint control. A separate simulation study found that ten of twelve fixed schedules stalled after hidden disruptions. Event-triggered replanning completed all twelve episodes. The experiment also identified higher mean delays for two train classes and weak optimization bounds.
These results support further evaluation of validated portfolio selection on synthetic traffic. The project has no authority over railway infrastructure.""")
sub('Keywords')
para('Railway dispatch, digital twin, constraint programming, discrete-event simulation, graph learning, masked policy optimization, audit integrity.')
indices(True)
title('Abbreviations');glossary()
title('Introduction and railway scheduling background');intro()
literature();requirements()
title('Proposed architecture and implementation tools');architecture();tech()
modules()
title('Integration and interface evidence');screens()
title('Development milestones and software testing');history()
studies(False);finish();refs();commands()
save('Complete_Project_Report')
begin('RailOpt AI','Complete architecture handbook\nComponent contracts, execution paths and research evidence')
indices(False)
title('System overview and design rationale');intro();tech();architecture()
algorithm();modules(True)
title('Application boundary and user workflows');screens()
api()
title('Implementation history and verification');history()
studies(True);finish();refs();commands()
save('Complete_Architecture_Handbook')



friend=True
begin('RailOpt AI — Complete Project Knowledge and Research Reference','A teammate’s guide to explaining the system, tracing the evidence and defending the research')
indices(False)
title('Part 1   /   Understand the project');intro()
para('Start on the dashboard. Follow one train, identify its next block and ask who else needs that space. Read the clock as simulated time. When a recommendation appears, ask three separate questions. Does the timetable obey every modeled rule? Does it improve the selected measure? Is the snapshot still current? Only then discuss what a controller might record.')
title('Part 2   /   Understand the technologies');tech()
para('Follow a single click. React sends the scenario and version to FastAPI. The service reads the journal through SQLAlchemy and reconstructs the twin. Schedulers propose times. A separate validator checks them. Back in the browser the user sees actual evidence. After a decision the ledger stores the review. SimPy and model training belong to separate experiments.')
title('Part 3   /   Understand the modules');architecture()
sub('An input and its possible output')
para('A simplified example has a request for resource B during [300, 540) and another during [420, 600). Intersect them by taking the later start and earlier end. The detector has 120 seconds of overlapping demand if capacity is one. An option that holds the second train for 120 seconds can remove that local overlap. The validator still checks the entire journey. On a mismatch the result is withheld.')
algorithm();modules();screens()
title('Part 4   /   Development history');history()
title('Part 5   /   Research results database')
para('Use the original phase and partition when quoting a result. For the final experiment the row keys are seed and method in backend/experiments/phase17/planning.csv. Look up the corresponding attempt and compressed case for validation status. Execution metrics instead come from simulation.csv and journeys.csv. The file exceptions.json includes the unsuccessful observations.')
studies(True)
title('Part 6   /   Writing a research paper')
sub('Possible titles')
para('Independent validation of hybrid dispatch proposals on synthetic railway timetables\nDo learned hints help under matched solver budgets? A paired railway scheduling study\nSchedule quality and disruption recovery in a synthetic railway digital twin')
sub('Build an argument')
para("""Open the abstract with the conflict between limited capacity and competing train requests. In one sentence describe the shared snapshot, candidate generators and gate. State the exact cohort, a principal estimate with its comparator, one adverse result and the advisory scope. Do not claim universal novelty.
Ask whether a validated portfolio improves mean weighted delay against EDD, whether the improvement persists against conventional multi-hint search, and what happens to fixed schedules when disruptions appear. Separate assessed and realized questions throughout.
Describe the reproducible contributions as an integrated comparison framework, independent evidence gate, budget control and matched simulation study. Explain the freeze, seed screening, objective, eligibility, tie handling, missing hint and inference procedure before presenting results.
For the main paper use the matched scatter, confidence interval and equal-budget figures. Add the class table and outcome chart to make the trade-offs visible. State both runtime and solution quality. Put all ten comparisons and failures in an appendix.
Discuss how candidate selection can retain strong conventional schedules, why a legal action may be costly and why a wide bound prevents an optimality claim. Cite the original papers in the references and the appropriate repository artifact for each measurement. Avoid claims of certified safety, national scalability or real-world savings.""")
title('Part 7   /   Preparing the presentation')
table('Suggested presentation plan',[['Slide','Visual','Speaking point']]+[x.split('|') for x in """1. Question|Two trains and a block|Who waits, and how do we check that choice?
2. Motivation|Worked cost example|Total delay and weighted delay can disagree.
3. Boundary|Use cases|The controller reviews a proposal. No signal commands exist.
4. Twin|Lifecycle|Replay only accepted events to derive the present.
5. Conflict|Resource graph|Connect competing trains through evidence.
6. Search|Candidate flow|Keep conventional schedules alongside solver results.
7. Learning|Pair and action diagrams|Prediction, legality and schedule quality are different tasks.
8. Evidence|Validator and audit|Rebind the snapshot and verify the decision history.
9. Method|Six-family table|Use 600 held-out scenarios and matched solver opportunities.
10. Result|Paired scatter|395 EDD wins for Hybrid and 205 ties.
11. Control|Ablation chart|Report 1.43% saving alongside the higher elapsed cost.
12. Recovery|Completion bars|Ten hidden fixed schedules stalled.
13. Maintenance|Window comparison|Every eligible option retains mandatory work.
14. Trade-offs|Class plot and gaps|Some classes lost and no optimum was certified.
15. Conclusion|Live console|End with a verified option and the limits of the evidence.""".splitlines()],[1,1.3,2.5])
title('Part 8   /   Writing a college report')
para("""Begin with the approved institutional cover and add only verified names. Prepare the abstract last. Define the scheduling problem, train obligations, synthetic environment and practical scope before discussing models. Use the literature review to explain what each comparison tests.
Give the architecture its own chapter. Redraw the data flow from scenario through validator to reviewer. Include the lifecycle, ER relationships and worked objective. Explain each algorithm in terms of inputs, choices, output and failure behavior. Place API details and reproducibility commands in appendices.
Separate development metrics from the final study. Include a table with units, denominator, metric definition and exact source for each reported value. A screenshot demonstrates interaction, while a saved experiment supports a numerical comparison. Refer to every diagram in the surrounding discussion.
End with limitations, future experiments, references and appendices. Refresh Word indexes after editing, export the PDF and check table headers, page breaks and formula symbols. Do not invent signatures, certificates, collaborators or measured field data.""")
title('Part 9   /   Viva and demonstration')
sub('One-minute explanation')
para('RailOpt AI is a synthetic railway decision-support project. When trains compete for a block or platform, we reconstruct a digital twin and compare several dispatch schedules. Conventional rules, constraint optimization and learned hints propose possibilities. A separate validator checks every complete schedule. The console displays distinct options and records human review. Across 600 held-out scenarios our hybrid reduced mean weighted delay by 3.06 percent compared with earliest due date. It also required more computation, and some classes waited longer. We tested disruption recovery separately. The project has no physical control capability.')
sub('Three-minute explanation')
para("""Consider an express and a freight train approaching a shared track from opposite ends. Letting one through may block the other, and waiting can occupy a platform needed by a third train. Our project asks how to compare those choices without treating a model score as permission to move.
We generate synthetic railway cases and record events. Replaying those events gives a versioned view of trains and occupied resources. A detector identifies overlapping claims and restrictions. Five dispatch rules construct schedules with the same movement rules. A constraint solver searches for better sequences. A graph network offers pair preferences and a masked policy suggests allowed choices.
The crucial step is independent verification. A candidate needs the correct snapshot, all trains and consistent timings. We compute priority-weighted arrival delay from the checked schedule, remove duplicates and show up to three alternatives. A controller can review them and the application records the evidence in a tamper-evident chain. Nothing is transmitted to railway equipment.
We froze the methods and evaluated 600 fresh cases. The hybrid beat EDD in 395 and tied in 205. Its average saving was 3.06 percent. A stronger test gave a conventional search the same solver opportunities. The remaining average saving was 1.43 percent, with higher runtime. Learned methods alone were weaker. Mean delays increased for Passenger and Rajdhani.
Finally we ran separate simulated execution trials. Ten fixed schedules stalled after unannounced restrictions. Replanning finished all twelve surprise cases. This small experiment illustrates why recovery matters. It does not establish how the hybrid would perform on a live railway.""")
sub('Technical explanation')
para('Expand the three-minute version by tracing one row of planning.csv to the compressed case, matching the operational digest, fixing the solver budget, naming the hint source and recomputing the paired difference. Explain why an absent incumbent yields no cost. Show one simulation episode with PLAN_WITHHELD and compare its unfinished list with the replanned result. Close by explaining the external checkpoint assumption and why neither replay nor a valid schedule certifies physical safety.')
include('DEMO')

questions="""What does RailOpt AI recommend?|Train order, waiting and platform choices represented in checked schedules, plus hypothetical work windows.
What is a digital twin here?|A replayable representation of synthetic railway state at a specific scenario time.
Why does a block matter?|Its modeled capacity limits simultaneous use by trains.
What is a crossing?|Opposing trains pass using a suitable arrangement of tracks and waiting space.
What is an overtake?|A following train moves ahead using available parallel infrastructure.
What is a headway?|A required time separation between applicable movements.
What is a release time?|The earliest time a train can become available under its schedule and initial delay.
What is dwell?|The time a train stays at a station for its modeled stop.
Why distinguish a platform from a station?|A train needs an individually feasible track as well as available station capacity.
What is a closure?|A time interval when a resource cannot accept ordinary use.
What does reduced capacity mean?|Some use remains possible up to a smaller limit.
Why use synthetic data?|It allows repeatable controlled comparisons without claiming observations of actual operations.
What is a scenario family?|A group sharing the type of modeled operating conditions.
Which families were tested?|Normal, single disruption, compound disruption, congestion, opposing traffic and maintenance.
What does FCFS prioritize?|The earliest outstanding request.
What does EDD prioritize?|The earliest scheduled destination arrival.
Why can static priority be unfair?|Repeated high-priority requests can leave lower priorities waiting.
What does aging change?|Waiting adds credit to the dynamic ranking score.
How does most-delayed-first work?|Greater current lateness gives a request an earlier rank.
Can a rule force a grant?|No. The movement and resource checks still apply.
Why use half-open intervals?|One occupation can end at a boundary where the next begins if every other rule permits it.
What is the overlap predicate?|The later start must be strictly earlier than the earlier end.
How do capacity and headway differ?|Capacity limits simultaneous uses. Headway can require additional time separation.
What is a conflict graph?|A graph linking trains to conflict evidence such as competing timed claims.
Why a MultiGraph?|Two trains can share several distinct conflicts.
What is a snapshot version?|The accepted state revision used to detect stale requests.
Why also use a fingerprint?|Two inputs can share a version number while containing different evidence.
Why replay the journal?|It reconstructs state from accepted transitions and exposes divergence.
What does an invalid event change?|A rejected operation should leave the accepted snapshot unchanged.
What is weighted delay?|The sum of each nonnegative arrival delay times its priority.
Can an early arrival cancel a late one?|No. Negative tardiness is clipped to zero.
How does holding differ from lateness?|Holding is waiting imposed in the plan. Lateness compares arrival with the timetable.
What is CP-SAT?|A discrete constraint optimizer used to choose feasible times and resource assignments.
How is one platform selected?|Boolean alternatives for a mandatory visit sum to one.
Why optional intervals?|They participate in capacity checks only when the corresponding alternative is selected.
What is an incumbent?|The best feasible solution found so far.
What is a lower bound?|A certified floor on the optimum of the modeled minimization problem.
Does FEASIBLE mean optimal?|No. The search has a solution without the required proof.
What if a solve times out?|Use only a returned eligible, validated incumbent or another independently valid plan. Otherwise withhold.
What is a hint?|Candidate assignments that guide solver search.
Why an independent validator?|It recomputes feasibility and objectives without relying on solver or client claims.
What invalidates an otherwise valid plan?|A changed snapshot, missing obligations or mismatched policy prevents use.
Why remove duplicate plans?|Different algorithms can produce identical actions and occupy all display slots.
Why SimPy?|It advances a virtual clock through events without sleeping for the modeled time.
What is an unexpected disruption?|A restriction visible to dispatch only at its simulated onset.
What is a stall?|The episode cannot continue as required, for example after a plan is withheld.
What is a deadlock?|Interdependent waiting prevents progress, with a detected cycle in the modeled waits.
Why report unfinished trains?|Ignoring them can make an incomplete solution seem inexpensive.
What is a regression residual?|The difference between an observed value and a baseline estimate.
What is data leakage?|Use of future or evaluation information during fitting, feature construction or selection.
How was ETA quality measured?|Entry-time predictions were compared with locked outcomes using absolute and squared-error metrics.
Which regression model won?|A residual random forest selected separately from final test evaluation.
What was its locked MAE?|6.682 seconds for the reported synthetic entry tasks.
What does a GNN aggregate?|Messages from graph neighbors to update node representations.
What is a teacher order?|An ordering derived from a validated bounded CP solution for a comparable pair.
Why can accurate pairs give a poor plan?|Local predictions may be inconsistent or miss expensive downstream interactions.
Why mask PPO actions?|To restrict sampling to the current allowed requests.
What is the observation size?|Twenty padded request rows with twelve entries each, giving 240 values.
How is reward calculated?|Negative increase in accrued weighted delay divided by 100000.
Why use unit discount?|The complete sequence of incremental costs then telescopes to the final scaled objective.
Did PPO beat EDD alone?|No. Its Phase 12 weighted delay was 8.04% higher.
Did the raw learned policies win the final portfolio?|No. Learned contributions to first place came through assisted CP solves.
How often did assisted solutions win?|216 of 600, comprising 193 PPO-assisted and 23 GNN-assisted winners.
Why keep a multi-hint control?|It helps distinguish extra solver opportunities from differences in the proposal source.
Did both searches always execute three calls?|In 599 cases. A shared rejected hint left both with two searches at seed 90582.
Why 599 standalone CP observations?|The rejected probe supplied no eligible standalone CP cost.
How many EDD comparisons favored Hybrid?|395 wins, 205 ties and zero losses for Hybrid.
Why is dominance over EDD expected?|An eligible EDD plan remains in the candidate set used to minimize cost.
How large was the improvement against the control?|1.43% lower mean weighted delay on the matched synthetic cohort.
Why bootstrap scenarios rather than trains?|Trains in a scenario interact through the same resources.
How many bootstrap draws were used?|4000 resamples per comparison with generator seed 42.
What does Holm adjustment address?|Family-wise error in ten directional-balance tests.
Do the intervals have simultaneous coverage?|No. The reported percentile intervals are marginal.
Which classes experienced higher mean delay?|Passenger and Rajdhani relative to EDD.
Did planning gains prove realized hybrid gains?|No. Different execution strategies were evaluated in simulation.
How many hidden fixed schedules stalled?|Ten of twelve, leaving 200 unfinished train journeys.
What prevents optional cancellation of work?|Eligibility requires each requested uninterrupted duration within its permitted bounds.
Why can a work plan beat the reference?|Bounded searches can find different incumbents. The difference does not establish that a closure helps.
What makes audit writes atomic?|The event is the recorded decision and commits inside one serialized transaction.
What does idempotency protect against?|A repeated controller request creating multiple decision records.
Can the ledger detect complete administrator rewriting?|Only relative to a trusted external reference beyond the rewrite.
How many recommendation options were checked again?|1800 returned schedules across the final 600 cases.
How is identity trusted?|The authenticated server dependency supplies controller identity rather than a submitted name.
What remains unproven?|Field performance, safety certification, network-scale response and globally optimal timetables.""".splitlines()
assert len(questions)>=75
for i,q in enumerate(questions,1):
    if i in [1,21,41,61]:sub({1:'Foundations',21:'Engineering',41:'Advanced methods',61:'Research defence'}[i])
    a,b=q.split('|')
    doc.add_heading(str(i)+'   '+a,3)
    para(b)
title('Part 10   /   Quick reference')
glossary()
table('Final reference · phase17/summary.json',[['Method','Cases','Mean weighted seconds','Mean total seconds']]+[[k,r['available'],round(r['weighted']['mean'],2),round(r['total']['mean'],2)] for k,r in json.loads((E/'phase17/summary.json').read_bytes())['plans'].items()])
api();commands();refs()
save('Friend_Document')
