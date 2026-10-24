#!/usr/bin/env python3
"""Current V5.6.4 full replay, preserving the historical graph-only pipeline."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,datetime
ROOT=Path(__file__).resolve().parent
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--figures',action='store_true');a=ap.parse_args();out=a.out.resolve();assert __debug__ and not out.exists() and ROOT not in out.parents and ROOT!=out;out.mkdir(parents=True)
 commands=[[sys.executable,str(ROOT/'reproduce_graph_only.py'),'--out',str(out/'historical')],[sys.executable,str(ROOT/'code/replay_injective_current.py'),'--package',str(ROOT),'--legacy-run',str(out/'historical'),'--out',str(out/'current')]]
 if a.figures:commands[0].append('--figures');commands.append([sys.executable,str(ROOT/'figures/plot_minimum_budgets_current.py'),'--rows',str(out/'current/CURRENT_MINIMUM_BUDGETS_44.json'),'--out',str(out/'current/figures')])
 receipt={'status':'running','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':commands,'steps':[]};p=out/'REPORT.json'
 try:
  for i,cmd in enumerate(commands):
   p.write_text(json.dumps(receipt,indent=2)+'\n')
   with (out/f'step_{i+1}.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
   receipt['steps'].append({'command':cmd,'exit_code':r.returncode});assert r.returncode==0,cmd
  manifest=json.loads((ROOT/'PACKAGE_MANIFEST.json').read_text())['files'];assert all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v['sha256'] for k,v in manifest.items());receipt.update(status='passed',reference_files_unchanged=True,completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 except BaseException as e:receipt.update(status='failed',error=repr(e));raise
 finally:p.write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
