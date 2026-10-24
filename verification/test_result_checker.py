from pathlib import Path
import tempfile,subprocess,json,shutil,sys,argparse
P=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);B=ap.parse_args().out.resolve();assert not B.exists() and P not in B.parents;B.mkdir(parents=True);script=P/'verification/check_paper_results.py';run=P/'observed_run';bindings=json.loads((P/'verification/PAPER_RESULT_CHECK.json').read_text())['source_sha256'];results=[]
with tempfile.TemporaryDirectory(dir=B) as tmp:
 root=Path(tmp)
 for n in bindings:
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(run/n,p)
 cases=[('missing_output','population.json',None),('wrong_population','population.json',lambda d:d.update(R=28369)),('wrong_last_bound','remaining_rank/SUMMARY.json',lambda d:d.update(full_domain_F_upper=-44)),('failed_pipeline','REPORT.json',lambda d:d.update(status='failed'))]
 for name,n,fn in cases:
  p=root/n;raw=p.read_bytes()
  if fn is None:p.unlink()
  else:
   d=json.loads(raw);fn(d);p.write_text(json.dumps(d))
  r=subprocess.run([sys.executable,script,'--run',root],capture_output=True,text=True)
  if r.returncode==0:raise AssertionError('Corruption accepted: '+name)
  results.append({'case':name,'rejected':True,'returncode':r.returncode})
  p.write_bytes(raw)
 r=subprocess.run([sys.executable,'-O',script,'--run',root],capture_output=True,text=True);assert r.returncode!=0;results.append({'case':'optimized_python','rejected':True,'returncode':r.returncode})
 r=subprocess.run([sys.executable,script,'--run',root],capture_output=True,text=True);assert r.returncode==0;results.append({'case':'unmodified_bound_outputs','passed':True})
(B/'RESULT_CHECKER_TESTS.json').write_text(json.dumps({'status':'passed','cases':results,'scope':'Synthetic mutations to copied reports; not graph simulation or new empirical results.'},indent=2)+'\n');print('passed',len(results))
