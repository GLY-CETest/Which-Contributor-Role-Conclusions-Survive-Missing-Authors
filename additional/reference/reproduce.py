#!/usr/bin/env python3
"""Portable reference entry; default is offline integrity/arithmetic verification.

No implicit download, real-data execution, historical recovery, or batch runner.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,multiprocessing,os,signal,sys,time,unittest
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'science'))
LIMITS={'structure_seconds':60.0,'oracle_seconds':60.0,'rss_bytes':4*1024**3,'poll_seconds':0.05,'packing_max_nodes':50000,'oracle_assignments':200000}
QUERIES=('strict_single_role_majority','CHE_only_gt_REP_only','REP_only_gt_COM_only')
class VerificationError(ValueError):pass
class PhaseTimeout(TimeoutError):pass
def require(ok,message):
 if not ok:raise VerificationError(message)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def load(path):return json.loads(path.read_text())
def checked_path(root,name):
 rel=PurePosixPath(name)
 require(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name and str(rel)==name,'Unsafe relative input path')
 root=root.resolve(strict=True);p=root.joinpath(*rel.parts)
 require(not any(root.joinpath(*rel.parts[:i]).is_symlink() for i in range(1,len(rel.parts)+1)),'Symlink input rejected')
 require(p.is_file() and p.resolve(strict=True).is_relative_to(root),'Missing or escaped input: '+name)
 return p
def verify_file(root,pin,max_bytes=None):
 p=checked_path(root,pin['path']);n=p.stat().st_size
 if max_bytes is not None:require(n<=max_bytes,'Input safety size limit')
 if 'bytes' in pin:require(n==pin['bytes'],'Input byte length mismatch: '+pin['path'])
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 require(h.hexdigest()==pin['sha256'],'Input SHA256 mismatch: '+pin['path'])
 return p

def verify_package():
 require(__debug__ and not os.environ.get('PYTHONOPTIMIZE'),'Run without -O/-OO/PYTHONOPTIMIZE')
 manifest=load(ROOT/'MANIFEST.json')
 expected={pin['path'] for pin in manifest['files']}|{'MANIFEST.json'}
 actual={str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file()}
 require(len(expected)==len(manifest['files'])+1 and actual==expected,'Unexpected, duplicate, or missing distributed files; use -B to avoid bytecode files')
 for pin in manifest['files']:verify_file(ROOT,pin)
 frozen=load(ROOT/'provenance/frozen_code.json')['sha256']
 for name,expected in frozen.items():verify_file(ROOT,{'path':name,'sha256':expected})
 cases=load(ROOT/'protocol/cases.json')['cases'];require(len(cases)==1281,'Case universe incomplete')
 require(len({c['case_id'] for c in cases})==1281,'Duplicate case identity')
 require(sum(c['scenario']=='N' for c in cases)==183 and sum(c['scenario']=='C' for c in cases)==1098,'N/C count mismatch')
 return {'status':'pass','distributed_files_checked':len(manifest['files']),'frozen_science_and_original_test_files':len(frozen),'fixed_cases':len(cases),'scope':'package integrity and fixed registry; final classifications are checked by the outer index verifier'}

def verify_inputs(input_root):
 inputs=load(ROOT/'inputs/pins.json')['inputs']
 for pin in inputs:verify_file(input_root,pin,max_bytes=8*1024**2)
 return {'status':'pass','pinned_source_files':len(inputs),'raw_graph_evaluation':False,'downloaded':False}

def _oracle_N(view,raw,model,simple,seconds,checkpoint):
 import independent_raw,minimal_methods,c_method_core
 audit=simple['audit'];typed=simple['typed']
 def observe(a,p,v):checkpoint();c_method_core.observe(view,model,audit,a,p,v,typed)
 out=independent_raw.enumerate_oracle(raw,model,seconds=seconds,limit=200000,observe=observe);out['query_evidence']={}
 for q,ext in out.get('extrema',out.get('observed_extrema',{})).items():
  for side in ('min','max'):
   checkpoint();a=ext[side+'_assignment'];p=raw.evaluate(model,a);v=independent_raw.scores(p);require(v[q]==ext[side],'N endpoint replay mismatch');observe(a,p,v)
  lo,hi=ext['min'],ext['max'];both=lo<=0<hi if q==QUERIES[0] else lo<0<=hi
  out['query_evidence'][q]={'both_boolean_answers_witnessed':both,'classification':'variable' if both else minimal_methods.label(q,lo,hi) if out['exact'] else 'unresolved','exact_interval':out['exact'],'complete_raw_endpoint_replay':'pass'}
 return out

def compute_reference(blob,manifest,model,mask=None,phase_callback=lambda *a:None,limits=None):
 """Pure input interface for tests; CLI obtains all empirical arguments from pins.

 One case, one-pass composition. No hidden-author map is accepted or generated.
 Timeout discards an interrupted phase's unaccepted evidence, not its status.
 """
 import minimal_methods,independent_raw,preflight,typed_bounds,typed_checker,c_method_core,bundle_method,masked_production,masked_raw
 limits=LIMITS if limits is None else limits;started=time.monotonic();phase='structure1';spent=0.0
 phase_start=started;allowance=limits['structure_seconds']
 def begin(name,seconds):
  nonlocal phase,phase_start,allowance
  require(seconds>0,'No phase time remaining');phase=name;phase_start=time.monotonic();allowance=seconds;phase_callback(name,phase_start,seconds)
 def checkpoint():
  if time.monotonic()-phase_start>=allowance:raise PhaseTimeout(phase)
 begin('structure1',limits['structure_seconds'])
 require(model in ('R','T','P'),'Invalid model');require(type(blob) is bytes and digest(blob)==manifest['source_sha256'],'Source identity mismatch')
 if mask is None:
  plain=preflight.decompress_bounded(blob,8*1024**2,64*1024**2);graph,address,nodes,repos,owners,unmapped=preflight.parse_and_own(plain)
  key=manifest['unit'].split('::',1)[1].casefold();report,_=preflight.check_slice(graph,address,nodes,owners,key,manifest,manifest['eligibility'],manifest['protocol_sha256'],{'path':manifest['source_file'],'sha256':manifest['source_sha256']},unmapped)
  require(report['invalid_role_edges']==report['cross_repo_role_dependencies']==report['instance_unmapped_eligible_objects']==0,'N original input gate rejected')
  view=minimal_methods.CompiledSlice(graph,manifest);raw=independent_raw.RawSlice(blob,manifest);checkpoint()
  audit=minimal_methods.audit_simple(view,model);a={o:-1 for o in raw.missing};p=raw.evaluate(model,a)
  require(tuple(view.missing)==tuple(raw.missing) and set(view.population(model))==set(raw.population(model)),'N production/raw domain mismatch')
  c_method_core.observe(view,model,audit,a,p,independent_raw.scores(p));supplies={k:sum(view.kinds[o]==k for o in view.missing) for k in ('COMMENT','COMMIT','ISSUE','PULL','REVIEW')}
  require(supplies=={k:sum(raw.kind[o]==k for o in raw.missing) for k in supplies},'N supply mismatch')
  typed=typed_bounds.compute(audit,supplies,manifest['eligibility']['exact_input_gate']);check=typed_checker.verify(typed,audit,supplies,{'status':'not_run_yet','exact':False})
  if typed['status']!='pending_review':typed['status']='verified_typed_bound'
  simple={'status':'verified_simple','audit':audit,'typed':typed,'typed_checker':check,'anchor_replay':'pass'}
 else:
  view=masked_production.compile_masked(blob,manifest,mask,checkpoint);raw=masked_raw.compile_masked(blob,manifest,mask,checkpoint)
  simple=c_method_core.simple(view,raw,model,manifest['eligibility']['exact_input_gate'],checkpoint)
 checkpoint();spent=time.monotonic()-phase_start
 begin('oracle',limits['oracle_seconds'])
 try:
  oracle=c_method_core.oracle(view,raw,model,simple,limits['oracle_seconds'],checkpoint) if mask is not None else _oracle_N(view,raw,model,simple,limits['oracle_seconds'],checkpoint)
  checkpoint()
 except PhaseTimeout:
  oracle={'status':'timeout','exact':False,'query_evidence':{},'note':'Interrupted phase discarded; no unaccepted extrema or exact claim retained.'}
 oracle_seconds=time.monotonic()-phase_start
 bundle={'status':'pending_review','reason':'Original multi-author gate retained'};evidence=None
 if simple['typed']['status']=='verified_typed_bound':
  try:
   begin('structure2',limits['structure_seconds']-spent)
   out=bundle_method.compute(view,raw,model,simple['audit'],simple['typed'],oracle,phase_start+allowance,max_nodes=limits['packing_max_nodes'],checkpoint=checkpoint)
   bundle=c_method_core.augment_bundle_evidence(out['result'],oracle) if mask is not None else out['result']
   evidence={'problem':{k:v for k,v in out['problem'].items() if k!='anchor_profiles'},'packing':out['packing'],'replay':out['replay']}
   encode(evidence);checkpoint()
  except PhaseTimeout:
   bundle={'status':'timeout','interval_exact':False,'upper_endpoint_exact':False};evidence=None
  spent+=time.monotonic()-phase_start
 # Drop individual role-profile maps; preserve only aggregates and index witnesses.
 simple_public={k:v for k,v in simple.items() if k not in ('audit','anchor_assignment')};simple_public['audit']={k:v for k,v in simple['audit'].items() if k not in ('anchor_profiles','floor_profiles','ceiling_profiles')}
 result={'status':'reference_case_finished','schedule':'one_case_one_pass_reference_not_historical_full_queue','model':model,'scenario':'C' if mask is not None else 'N','simple':simple_public,'oracle':oracle,'bundle':bundle,'certificate':evidence,'timings':{'structure_seconds':spent,'oracle_seconds':oracle_seconds,'reference_wall_seconds':time.monotonic()-started},'raw_source_redistributed':False,'individual_role_profiles_included':False}
 result['all_applicable_stages_complete']=oracle['status'] in ('complete','not_applicable_domain_limit') and (bundle['status']=='pending_review' or bundle['status']=='verified_bundle_result' and bundle['search_complete'] is True)
 result['all_applicable_stages_complete_is_not_whole_interval_exact']=True
 begin('serialization',limits['structure_seconds']-spent)
 encode(result);checkpoint();spent+=time.monotonic()-phase_start
 result['timings']['structure_seconds']=spent
 return result

def _rss(pid):
 try:
  fields=(Path('/proc')/str(pid)/'statm').read_text().split();return int(fields[1])*os.sysconf('SC_PAGE_SIZE')
 except (FileNotFoundError,ProcessLookupError):return None

def _worker(conn,input_root,case):
 try:
  import resource
  resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3))
  def timeout(signum,frame):raise PhaseTimeout('hard phase timer')
  signal.signal(signal.SIGALRM,timeout)
  input_start=time.monotonic();conn.send(('phase','input',input_start,60.0));signal.setitimer(signal.ITIMER_REAL,60.0)
  pin=case['source_pin'];blob=verify_file(Path(input_root),pin,8*1024**2).read_bytes();manifest=load(verify_file(ROOT,case['slice_pin']))
  mask=load(verify_file(ROOT,case['mask_pin'])) if case['scenario']=='C' else None
  io_seconds=time.monotonic()-input_start;limits=dict(LIMITS);limits['structure_seconds']-=io_seconds
  def phase(name,start,seconds):
   signal.setitimer(signal.ITIMER_REAL,seconds);conn.send(('phase',name,start,seconds))
  result=compute_reference(blob,manifest,case['model'],mask,phase,limits)
  result['timings']['pinned_input_IO_seconds']=io_seconds;result['timings']['structure_seconds']+=io_seconds
  final_start=time.monotonic();remaining=LIMITS['structure_seconds']-result['timings']['structure_seconds']
  require(remaining>0,'No structure time for final payload encoding');phase('final_payload',final_start,remaining)
  payload=encode(result);finished=time.monotonic();total_structure=result['timings']['structure_seconds']+finished-final_start
  if total_structure>LIMITS['structure_seconds']:raise PhaseTimeout('final payload encoding')
  receipt={'finished_monotonic':finished,'structure_seconds_including_final_encoding':total_structure,'oracle_seconds':result['timings']['oracle_seconds'],'oracle_accepted':result['oracle']['status']!='timeout' or bool(result['oracle'].get('query_evidence')),'final_payload_encoding_seconds':finished-final_start,'worker_maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
  signal.setitimer(signal.ITIMER_REAL,0);conn.send(('complete',payload,receipt))
 except BaseException as e:
  signal.setitimer(signal.ITIMER_REAL,0)
  conn.send(('failure',{'status':'timeout' if isinstance(e,PhaseTimeout) else 'error','error_type':type(e).__name__,'detail':str(e),'accepted_result':False}))
 finally:conn.close()

def new_output(path,input_root):
 root=ROOT.resolve();parent=path.parent.resolve(strict=True);target=parent/path.name;inp=input_root.resolve(strict=True)
 require(not path.is_symlink() and not path.exists(),'Output already exists; refusing overwrite')
 require(not target.is_relative_to(root) and not target.is_relative_to(inp),'Output must be outside package and inputs')
 target.mkdir(mode=0o700,exist_ok=False);return target

def valid_resource_receipt(receipt,deadline,phase_deadline):
 try:
  fields=('finished_monotonic','structure_seconds_including_final_encoding','oracle_seconds','final_payload_encoding_seconds','worker_maximum_rss_bytes')
  if not all(type(receipt[k]) in (int,float) and math.isfinite(receipt[k]) and receipt[k]>=0 for k in fields):return False
  if type(receipt['oracle_accepted']) is not bool:return False
  return receipt['structure_seconds_including_final_encoding']<=LIMITS['structure_seconds'] and (not receipt['oracle_accepted'] or receipt['oracle_seconds']<=LIMITS['oracle_seconds']) and receipt['worker_maximum_rss_bytes']<=LIMITS['rss_bytes'] and receipt['finished_monotonic']<=min(deadline,phase_deadline)
 except (KeyError,TypeError):return False

def run_case(case_id,input_root,out,execute=False):
 require(execute,'Reference execution requires explicit --execute')
 verify_package();cases=load(ROOT/'protocol/cases.json')['cases'];matches=[c for c in cases if c['case_id']==case_id];require(len(matches)==1,'Unknown fixed case ID');case=matches[0]
 verify_file(input_root,case['source_pin'],8*1024**2)
 require(sys.platform.startswith('linux') and Path('/proc/self/statm').is_file(),'Reference resource supervisor requires Linux /proc; no unmetered fallback')
 output=new_output(out,input_root);ctx=multiprocessing.get_context('spawn');recv,send=ctx.Pipe(False);child=ctx.Process(target=_worker,args=(send,str(input_root.resolve()),case));child.start();send.close()
 deadline=time.monotonic()+125.0;phase_deadline=time.monotonic()+60.0;payload=None;failure=None;peak=0;receipt=None
 try:
  while True:
   while recv.poll():
    try:msg=recv.recv()
    except EOFError:break
    if msg[0]=='phase':phase_deadline=msg[2]+msg[3]
    elif msg[0]=='complete':
     receipt=msg[2]
     valid=valid_resource_receipt(receipt,deadline,phase_deadline)
     if valid:payload=msg[1]
     else:failure={'status':'resource_receipt_rejected','accepted_result':False,'resource_receipt':receipt}
    elif msg[0]=='failure':failure=msg[1]
   if payload is not None or failure is not None:break
   if not child.is_alive():failure={'status':'worker_exit_without_result','exitcode':child.exitcode,'accepted_result':False};break
   rss=_rss(child.pid)
   if rss is None:
    if child.is_alive():failure={'status':'resource_measurement_unavailable','accepted_result':False};break
   else:
    peak=max(peak,rss)
    if rss>LIMITS['rss_bytes']:failure={'status':'memory_limit','accepted_result':False};break
   if time.monotonic()>min(deadline,phase_deadline+0.2):failure={'status':'timeout','accepted_result':False,'note':'Supervisor hard limit; no accepted complete result.'};break
   time.sleep(LIMITS['poll_seconds'])
 finally:
  if child.is_alive():child.terminate()
  child.join(2)
  if child.is_alive():child.kill();child.join()
  recv.close()
 result=json.loads(payload) if payload is not None else failure
 if payload is not None:
  result['resource_receipt']=receipt;result['timings']['structure_seconds']=receipt['structure_seconds_including_final_encoding'];result['timings']['final_payload_encoding_seconds']=receipt['final_payload_encoding_seconds']
 result.update(case_id=case_id,source_sha256=case['source_pin']['sha256'],slice_sha256=case['slice_pin']['sha256'],maximum_sampled_worker_rss_bytes=peak,rss_poll_seconds=0.05,rss_overshoot_possible=True,historical_run_reproduced=False)
 (output/'result.json').write_bytes(encode(result));(output/'case.json').write_bytes(encode(case))
 return {'status':result['status'],'case_id':case_id,'output':'result.json','historical_run_reproduced':False},0 if payload is not None else 1

def selftest():
 verify_package();sys.path.insert(0,str(ROOT/'tests'));suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=1).run(suite)
 return {'status':'pass' if result.wasSuccessful() else 'fail','tests_run':result.testsRun,'synthetic_and_CLI_only':True,'empirical_runs':0},0 if result.wasSuccessful() else 1

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command');s.add_parser('verify-package');s.add_parser('selftest');v=s.add_parser('verify-inputs');v.add_argument('--input-root',type=Path,required=True)
 r=s.add_parser('reference-case');r.add_argument('--case',required=True);r.add_argument('--input-root',type=Path,required=True);r.add_argument('--out',type=Path,required=True);r.add_argument('--execute',action='store_true')
 a=p.parse_args(argv)
 try:
  if a.command in (None,'verify-package'):result,code=verify_package(),0
  elif a.command=='verify-inputs':verify_package();result,code=verify_inputs(a.input_root),0
  elif a.command=='selftest':result,code=selftest()
  else:result,code=run_case(a.case,a.input_root,a.out,a.execute)
  print(json.dumps(result,ensure_ascii=False,indent=2));return code
 except (ValueError,OSError,KeyError) as e:
  print(json.dumps({'status':'fail','error_type':type(e).__name__,'detail':str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
