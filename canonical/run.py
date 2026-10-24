#!/usr/bin/env python3
"""Reconstruct the deterministic 808 certificate and independently verify it."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--graphs-package',type=Path,default=ROOT.parent/'science');a=ap.parse_args()
 if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):raise RuntimeError('Assertions must remain enabled')
 out=a.out.resolve();pkg=a.graphs_package.resolve()
 if out.exists() or out==ROOT or ROOT in out.parents:raise ValueError('Output must be new and outside canonical')
 pins=json.loads((pkg/'INPUT_GRAPHS.json').read_text())['graphs']
 graphs=pkg/'inputs/graphs';assert len(pins)==100
 assert {p.name for p in graphs.glob('*.json')}=={Path(x['relative_path']).name for x in pins}
 for pin in pins:
  p=graphs/Path(pin['relative_path']).name
  assert p.stat().st_size==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
 out.mkdir(parents=True);runtime=out/'runtime';shutil.copytree(ROOT/'src',runtime)
 env=dict(os.environ,ROLE_GRAPH_PACKAGE=str(pkg),PYTHONDONTWRITEBYTECODE='1')
 report={'status':'running','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.version,'steps':[],'input_graphs':100}
 start=time.monotonic()
 try:
  for script in ['reconstruct.py','reconstruct_quotas.py','degree_certificate.py','audit.py','check_quota.py']:
   t=time.monotonic()
   with (out/(script+'.log')).open('w') as log:
    p=subprocess.run([sys.executable,script],cwd=runtime,env=env,stdout=log,stderr=subprocess.STDOUT)
   report['steps'].append({'script':script,'seconds':time.monotonic()-t,'exit_code':p.returncode})
   if p.returncode:raise RuntimeError('Failed: '+script)
  result=json.loads((runtime/'RESULT.json').read_text());quota=json.loads((runtime/'QUOTA_RESULT.json').read_text())
  assert result['graphs']==100 and result['missing']==3037 and result['errors']==0 and quota['errors']==0
  assert result['counts']=={'base_role1':632,'base_role4':90,'base_role8':14,'base_issue':18,'extension_issue':54}
  assert result['stage_totals']['final']['histogram']['48']==1164 and result['stage_totals']['final']['histogram']['34']==1165
  report.update(status='passed',counts=result['counts'],graphs=100,missing=3037,account_stage_masks=sum(s['population'] for s in result['stage_totals'].values()),errors=0)
 except BaseException as e:report.update(status='failed',error=str(e));raise
 finally:
  report.update(seconds=time.monotonic()-start,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
  (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
