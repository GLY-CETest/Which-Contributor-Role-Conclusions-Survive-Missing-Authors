#!/usr/bin/env python3
"""Sequential fixed-case reference replay; no historical scheduler or new algorithm.

No download or installation. All paths explicit, outputs separate, resume never retries.
"""
import argparse,datetime,hashlib,json,os,pathlib,resource,subprocess,sys,time

def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
 tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,indent=2)+'\n');tmp.replace(p)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--package',type=pathlib.Path,required=True);ap.add_argument('--input-root',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True)
 ap.add_argument('--budget-seconds',type=float,default=6600);ap.add_argument('--resume',action='store_true');ap.add_argument('--pilot',action='store_true');ap.add_argument('--dry-run',action='store_true')
 a=ap.parse_args();pkg=a.package.resolve(strict=True);inp=a.input_root.resolve(strict=True);out=a.out.resolve()
 if not 140<=a.budget_seconds<=6600:ap.error('Budget must be140..6600seconds, leaving600of7200for audit')
 if out.is_relative_to(pkg) or out.is_relative_to(inp):ap.error('Output must be outside package and inputs')
 registry=load(pkg/'protocol/cases.json')['cases'];binding={p:digest(pkg/p) for p in ('MANIFEST.json','protocol/cases.json','provenance/frozen_code.json')}
 if len(registry)!=1281 or len({c['case_id'] for c in registry})!=1281:raise ValueError('Not frozen1281-case registry')
 # Verification is same original offline reference entry; no imported downloaded setup.
 if a.dry_run:
  print(json.dumps({'planned':2 if a.pilot else 1281,'fixed_pilot':['N-0001','C-0001'],'binding':binding,'executes_science':False},indent=2));return
 if out.exists() and not a.resume:ap.error('Existing output requires --resume; never overwritten')
 out.mkdir(parents=True,exist_ok=True);(out/'cases').mkdir(exist_ok=True)
 statepath=out/'state.json'
 if statepath.exists():
  state=load(statepath)
  if state['binding']!=binding:raise ValueError('Resume binding differs')
  if state['budget_seconds']!=a.budget_seconds:raise ValueError('Resume budget differs')
 else:
  if list((out/'cases').iterdir()):raise ValueError('Untracked oldcase files')
  state={'binding':binding,'budget_seconds':a.budget_seconds,'charged_seconds':0,'completed':[],'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'same-input single-pass reference, not historical timing/two-pass schedule'}
 lock=out/'RUNNING.lock'
 fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.write(fd,str(os.getpid()).encode());os.close(fd)
 try:
  state.update(running=True,pid=os.getpid());state.pop('stop_reason',None);save(statepath,state)
  for cmd in ('verify-package','verify-inputs'):
   command=[sys.executable,'-B',str(pkg/'reproduce.py'),cmd]+(['--input-root',str(inp)] if cmd=='verify-inputs' else[])
   before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic()
   with (out/(cmd+'.log')).open('a') as f:r=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
   after=resource.getrusage(resource.RUSAGE_CHILDREN);state['charged_seconds']+=max(time.monotonic()-start,after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime);save(statepath,state)
   if r.returncode:raise ValueError(cmd+' failed; inspect log')
  for case in registry:
   cid=case['case_id']
   if a.pilot and cid not in ('N-0001','C-0001'):continue
   if cid in state['completed']:
    # A completed failed case is retained as failure, never retried implicitly.
    if not (out/'cases'/f'{cid}.receipt.json').exists():raise ValueError('Missing completed receipt '+cid)
    continue
   if state['charged_seconds']+140>a.budget_seconds or (out/'STOP_AFTER_CURRENT').exists():state['stop_reason']='budget_or_explicit_stop';break
   target=out/'cases'/cid
   if target.exists():raise ValueError('Untracked partial output '+cid+'; preserve and investigate, do not rerun')
   state['active_case']=cid;save(statepath,state)
   before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic()
   cmd=[sys.executable,'-B',str(pkg/'reproduce.py'),'reference-case','--case',cid,'--input-root',str(inp),'--out',str(target),'--execute']
   with (out/'cases'/f'{cid}.log').open('w') as f:proc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
   after=resource.getrusage(resource.RUSAGE_CHILDREN);wall=time.monotonic()-start;cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime
   rp=target/'result.json';r=load(rp) if rp.exists() else{}
   rec={'case_id':cid,'exit_code':proc.returncode,'wall_seconds':wall,'cpu_seconds':cpu,'charged_seconds':max(wall,cpu),'status':r.get('status','no_result'),'all_applicable_stages_complete':r.get('all_applicable_stages_complete',False),'oracle_status':r.get('oracle',{}).get('status'),'bundle_status':r.get('bundle',{}).get('status'),'certificate_present':bool(r.get('certificate')),'result_sha256':digest(rp) if rp.exists() else None}
   save(out/'cases'/f'{cid}.receipt.json',rec)
   with (out/'receipts.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n');f.flush();os.fsync(f.fileno())
   state['charged_seconds']+=rec['charged_seconds'];state['completed'].append(cid);state['last_record']=rec;state.pop('active_case',None);save(statepath,state);print(json.dumps(rec),flush=True)
  state['stop_reason']=state.get('stop_reason','pilot_finished' if a.pilot else 'registry_finished')
 finally:
  state['running']=False;save(statepath,state);lock.unlink()
if __name__=='__main__':main()
