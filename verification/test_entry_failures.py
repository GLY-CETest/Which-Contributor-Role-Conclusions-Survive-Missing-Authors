from pathlib import Path
import tempfile,subprocess,json,shutil,sys,argparse,hashlib
P=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);B=ap.parse_args().out.resolve();assert not B.exists() and P not in B.parents;B.mkdir(parents=True);rows=[]
def call(name,cmd,expected):
 r=subprocess.run([str(x) for x in cmd],capture_output=True,text=True)
 assert r.returncode==expected,(name,r.returncode,r.stderr)
 rows.append({'case':name,'exit_code':r.returncode,'expected':expected})
with tempfile.TemporaryDirectory(dir=B) as tmp:
 t=Path(tmp);d=t/'fixture_package';d.mkdir();s=t/'source';s.mkdir();data=b'explicitly synthetic input fixture\n';pin={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'url':'https://invalid.invalid/not-used','upstream_path':'fixture.txt','destinations':['inputs/fixture.txt']}
 shutil.copy2(P/'download_inputs.py',d/'download_inputs.py');(d/'INPUT_DOWNLOADS.json').write_text(json.dumps({'entries':[pin]}))
 call('missing_check_fails',[sys.executable,d/'download_inputs.py','--check-only'],2)
 (s/'inputs').mkdir();(s/'inputs/fixture.txt').write_bytes(data)
 call('local_verified_install',[sys.executable,d/'download_inputs.py','--from-package',s],0)
 call('existing_good_no_network',[sys.executable,d/'download_inputs.py'],0)
 (d/'inputs/fixture.txt').write_bytes(b'corrupt')
 call('bad_existing_input_rejected',[sys.executable,d/'download_inputs.py','--from-package',s],1)
 assert (d/'inputs/fixture.txt').read_bytes()==b'corrupt'
 call('corrupt_check_fails',[sys.executable,d/'download_inputs.py','--check-only'],1)
 # All root-entry rejection tests occur before scientific work or output creation.
 call('inside_package_output_rejected',[sys.executable,P/'reproduce.py','--out',P/'forbidden-output'],2)
 call('existing_output_rejected',[sys.executable,P/'reproduce.py','--out',B],2)
 call('optimized_python_rejected',[sys.executable,'-O',P/'reproduce.py','--out',t/'never-output'],2)
 shutil.copy2(P/'reproduce.py',d/'reproduce.py');(d/'MANIFEST.json').write_text(json.dumps({'files':{'missing-input':{'sha256':'0'*64,'bytes':1}}}))
 call('missing_execution_pin_fails',[sys.executable,d/'reproduce.py','--out',t/'missing-pin-output'],1)
 assert not (t/'missing-pin-output').exists()
(B/'ENTRY_FAILURE_TESTS.json').write_text(json.dumps({'status':'passed','scope':'Synthetic fixture and entry-point rejection tests; no new scientific observation and no downloads.','cases':rows},indent=2)+'\n');print('PASS',len(rows))
