#!/usr/bin/env python3
"""Offline numerical reproduction, current deterministic certificates, and figures."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,platform,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parent
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--figures',action='store_true');a=ap.parse_args()
 if sys.version_info<(3,10) or not __debug__ or os.environ.get('PYTHONOPTIMIZE'):ap.error('Python >=3.10 and assertions required')
 out=a.out.resolve()
 if out.exists() or out==ROOT or ROOT in out.parents:ap.error('Output must be new and outside package')
 # The integrated ESE snapshot has its own inventory; retain the historical one.
 manifest_path=ROOT/'ESE_RELEASE_MANIFEST.json'
 if not manifest_path.is_file():manifest_path=ROOT/'MANIFEST.json'
 manifest=json.loads(manifest_path.read_text())['files']
 for n,x in manifest.items():
  f=ROOT/n
  if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=x['sha256']:raise RuntimeError('Integrity mismatch: '+n)
 out.mkdir(parents=True);(out/'logs').mkdir();env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',MPLCONFIGDIR=str(out/'plot-cache'),MPLBACKEND='Agg')
 start=time.monotonic();report={'status':'running','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'steps':[],'historical_MILP_search_rerun':False,'original_extractor_recovered':False}
 def step(name,cmd):
  t=time.monotonic()
  with (out/'logs'/f'{name}.log').open('w') as log:r=subprocess.run([str(x) for x in cmd],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
  report['steps'].append({'name':name,'command':[str(x) for x in cmd],'exit_code':r.returncode,'seconds':round(time.monotonic()-t,3)})
  (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
  if r.returncode:raise RuntimeError(name+' failed; see logs')
  print('PASS',name,flush=True)
 try:
  cmd=[sys.executable,ROOT/'science/reproduce_current.py','--out',out/'majority']
  if a.figures:cmd.append('--figures')
  step('bounds_and_majority',cmd)
  step('current_deterministic_808',[sys.executable,ROOT/'canonical/run.py','--out',out/'canonical'])
  step('canonical_pointwise_masks',[sys.executable,ROOT/'canonical/compare_masks.py','--run',out/'canonical'])
  step('ranking_282',[sys.executable,ROOT/'science/code/replay_ranking_extension.py','--package',ROOT/'science','--prior-run',out/'majority','--canonical-run',out/'canonical','--out',out/'ranking'])
  step('all_external_injective',[sys.executable,ROOT/'science/code/replay_all_injective_5_63.py','--package',ROOT/'science','--out',out/'injective'])
  step('cross_graph_identity',[sys.executable,ROOT/'science/code/check_crossgraph_identity.py','--out',out/'identity'])
  step('population_census',[sys.executable,ROOT/'census.py','--out',out/'population.json'])
  step('three_factor_candidates',[sys.executable,ROOT/'science/code/replay_three_factor_history.py','--out',out/'three_factor'])
  if (ROOT/'validation/run.py').exists():step('additional_validation',[sys.executable,ROOT/'validation/run.py','--out',out/'validation'])
  step('exact_R_build',[sys.executable,ROOT/'science/bundle_endpoints/build_r.py','--package-root',ROOT,'--out',out/'exact_R'])
  step('exact_R_verify',[sys.executable,ROOT/'science/bundle_endpoints/verify_r.py','--package-root',ROOT,'--cert-dir',out/'exact_R','--out',out/'exact_R_check'])
  step('exact_TP_build',[sys.executable,ROOT/'science/bundle_endpoints/build_tp.py','--package-root',ROOT,'--out',out/'exact_TP'])
  step('exact_TP_verify',[sys.executable,ROOT/'science/bundle_endpoints/verify_tp.py','--package-root',ROOT,'--cert-dir',out/'exact_TP','--out',out/'exact_TP_check'])
  step('remaining_rank_build',[sys.executable,ROOT/'science/remaining_rank/produce.py','--package-root',ROOT,'--out',out/'remaining_rank'])
  step('remaining_rank_verify',[sys.executable,ROOT/'science/remaining_rank/verify.py','--package-root',ROOT,'--cert-dir',out/'remaining_rank','--out',out/'remaining_rank_check'])
  step('current_rank_promotion',[sys.executable,ROOT/'science/code/promote_remaining_order.py','--package-root',ROOT,'--run-root',out])
  step('tp_remaining_order_build',[sys.executable,ROOT/'science/tp_remaining_order/produce.py','--package-root',ROOT,'--out',out/'tp_remaining_order'])
  step('tp_remaining_order_verify',[sys.executable,ROOT/'science/tp_remaining_order/verify.py','--package-root',ROOT,'--cert-dir',out/'tp_remaining_order','--out',out/'tp_remaining_order_check'])
  step('tp_current_rank_promotion',[sys.executable,ROOT/'science/code/promote_tp_remaining_order.py','--package-root',ROOT,'--run-root',out])
  if a.figures:
   dest=out/'figures';dest.mkdir()
   shutil.copy2(ROOT/'figures/render_rank_figure.py',dest/'render_rank_figure.py')
   shutil.copy2(out/'canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json',dest/'CANONICAL_QUOTA_CONSTRUCTION.json')
   for model in 'RTP':shutil.copy2(out/f'ranking/CURRENT_{model}_ADJACENT_NINE.json',dest/f'{model}_ADJACENT_NINE.json')
   step('current_rank_figure',[sys.executable,dest/'render_rank_figure.py','--run-root',out,'--out',dest/'output'])
  for n,x in manifest.items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==x['sha256'],n
  report.update(status='passed',package_unchanged=True)
 except BaseException as e:report.update(status='failed',error=repr(e));raise
 finally:
  report.update(seconds=round(time.monotonic()-start,3),finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
  (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
