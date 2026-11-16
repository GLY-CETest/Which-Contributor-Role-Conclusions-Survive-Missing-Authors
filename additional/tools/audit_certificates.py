"""Read-only raw-semantic and certificate recheck, separate from numeric comparison."""
import pathlib,json,hashlib,sys,time,signal,argparse
SETUP_START=time.monotonic(); SETUP_CPU=time.process_time()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--package',type=pathlib.Path,required=True)
parser.add_argument('--input-root',type=pathlib.Path,required=True)
parser.add_argument('--results',type=pathlib.Path,required=True,help='Directory containing cases/<case_id>/{case,result}.json')
parser.add_argument('--out',type=pathlib.Path,required=True)
parser.add_argument('--budget-seconds',type=float,default=600.0)
args=parser.parse_args()
BASE=args.results.resolve();OUT=args.out.resolve();PKG=args.package.resolve();INPUT=args.input_root.resolve()
if args.budget_seconds<=0:parser.error('positive budget required')
if OUT==BASE or OUT.is_relative_to(PKG) or OUT.is_relative_to(INPUT) or OUT.is_relative_to(BASE/'cases'):parser.error('audit output must be separate from package, inputs and case outputs')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(PKG/'science'))
import independent_raw,masked_raw,bundle_checker,bundle_packing
h=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def require(v,msg):
 if not v:raise ValueError(msg)
for name,digest in load(PKG/'provenance/frozen_code.json')['sha256'].items():require(h((PKG/name).read_bytes())==digest,'frozen code changed')
registry={c['case_id']:c for c in load(PKG/'protocol/cases.json')['cases']}
blobs={}
for pin in load(PKG/'inputs/pins.json')['inputs']:
 b=(INPUT/pin['path']).read_bytes();require(len(b)==pin['bytes'] and h(b)==pin['sha256'],'source pin');blobs[pin['sha256']]=b
prior=[]
if (OUT/'receipts.jsonl').exists():prior=[json.loads(l) for l in (OUT/'receipts.jsonl').read_text().splitlines()]
done={x['case_id']:x for x in prior};charged=sum(x['charged_seconds'] for x in prior);budget=args.budget_seconds
overhead_file=OUT/'setup_charges.jsonl'
if overhead_file.exists():charged+=sum(json.loads(l)['charged_seconds'] for l in overhead_file.read_text().splitlines())
setup_cost=max(time.monotonic()-SETUP_START,time.process_time()-SETUP_CPU)
with overhead_file.open('a') as f:f.write(json.dumps({'charged_seconds':setup_cost,'kind':'setup_source_hashes_and_receipt_loading'})+'\n')
charged+=setup_cost
cache={};cache_order=[]
def raw_for(c):
 key=(c['slice_pin']['sha256'],c.get('mask_pin',{}).get('sha256'))
 if key in cache:return cache[key]
 mp=PKG/c['slice_pin']['path'];require(h(mp.read_bytes())==c['slice_pin']['sha256'],'slice pin');m=load(mp);blob=blobs[c['source_pin']['sha256']]
 if c['scenario']=='C':
  pp=PKG/c['mask_pin']['path'];require(h(pp.read_bytes())==c['mask_pin']['sha256'],'mask pin');raw=masked_raw.compile_masked(blob,m,load(pp))
 else:raw=independent_raw.RawSlice(blob,m)
 cache[key]=raw;cache_order.append(key)
 if len(cache_order)>3:del cache[cache_order.pop(0)]
 return raw

def assignment(raw,model,a):
 a={int(k):v for k,v in a.items()};require(set(a)==set(raw.missing),'assignment does not cover full missing set');require(all(type(v)is int and (v==-1 or v in raw.population(model)) for v in a.values()),'illegal author');return a

def audit(cid):
 p=BASE/'cases'/cid;r=load(p/'result.json');c=load(p/'case.json');require(c==registry[cid],'case registry mismatch');require(r['case_id']==cid and r['source_sha256']==c['source_pin']['sha256'],'result identity')
 raw=raw_for(c);model=c['model'];require(r['model']==model,'model mismatch')
 anchor={o:-1 for o in raw.missing};scores=independent_raw.scores(raw.evaluate(model,anchor))
 for q,d in r['simple']['audit']['queries'].items():require(scores[q]==d['anchor'],'anchor score mismatch')
 n=0
 oracle=r['oracle']
 for q,e in oracle.get('extrema',oracle.get('observed_extrema',{})).items():
  for side in ('min','max'):
   a=assignment(raw,model,e[side+'_assignment']);v=independent_raw.scores(raw.evaluate(model,a));require(v[q]==e[side],'oracle assignment score mismatch');n+=1
 cert=r.get('certificate');family_count=None
 if cert is not None:
  problem=cert['problem'];families={int(k):tuple(tuple(b) for b in v) for k,v in problem['families'].items()}
  independent=bundle_checker.regenerate_families(raw,model)
  require(families==independent['families'],'raw regenerated families differ');require(problem['anchor_F']==independent['anchor_F'],'family anchor mismatch')
  require(tuple(problem['population'])==tuple(sorted(raw.population(model))) and tuple(problem['missing'])==tuple(raw.missing),'certificate domain mismatch')
  verified=bundle_packing.verify_certificate(families,cert['packing']);require(verified['exact']==r['bundle']['upper_endpoint_exact'],'exactness mismatch')
  a=assignment(raw,model,cert['replay']['assignment']);v=independent_raw.scores(raw.evaluate(model,a))['REP_only_gt_COM_only'];require(v==cert['replay']['F']==r['bundle']['upper_endpoint_lower'],'bundle assignment score mismatch')
  problem2=dict(problem,families=families,anchor_profiles=independent['anchor_profiles'])
  lifted=bundle_checker.replay_selected(raw,model,problem2,[(x['recipient'],x['bundle']) for x in cert['packing']['selection']]);require(lifted['assignment']==a,'packing selection does not lift to stored assignment');n+=1;family_count=sum(map(len,families.values()))
 else:require(r['bundle']['status']=='pending_review','applicable certificate absent')
 return {'status':'pass','raw_assignment_replays':n,'anchor_replayed':True,'family_count':family_count,'certificate_present':cert is not None,'result_sha256':h((p/'result.json').read_bytes())}

def alarm(*_):raise TimeoutError('independent audit remaining budget exhausted')
signal.signal(signal.SIGALRM,alarm)
for cid,c in registry.items():
 p=BASE/'cases'/cid/'result.json'
 if not p.exists():continue
 if cid in done:
  require(done[cid]['result_sha256']==h(p.read_bytes()),'previously audited result changed');continue
 if charged>=budget:break
 start=time.monotonic();cpu=time.process_time();signal.setitimer(signal.ITIMER_REAL,budget-charged)
 try:rec=audit(cid)
 except Exception as e:rec={'status':'fail','error':repr(e),'result_sha256':h(p.read_bytes())}
 finally:signal.setitimer(signal.ITIMER_REAL,0)
 wall=time.monotonic()-start;proc=time.process_time()-cpu;cost=max(wall,proc);charged+=cost
 rec.update(case_id=cid,wall_seconds=wall,cpu_seconds=proc,charged_seconds=cost)
 with (OUT/'receipts.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n')
 done[cid]=rec
 state={'audited':len(done),'passed':sum(x['status']=='pass' for x in done.values()),'failed':sum(x['status']!='pass' for x in done.values()),'charged_seconds':charged,'budget_seconds':budget,'scope':'raw assignment/domain/query/family/packing recheck; no oracle enumeration or new method search','full_case_universe':1281}
 (OUT/'state.json').write_text(json.dumps(state,indent=2)+'\n')
 if rec['status']!='pass':print(json.dumps(rec),flush=True);break
 if len(done)%30==0:print(json.dumps(state),flush=True)
if (OUT/'state.json').exists():print(json.dumps(load(OUT/'state.json')),flush=True)
else:print(json.dumps({'audited':0,'charged_seconds':charged,'status':'no completed cases available'}),flush=True)
