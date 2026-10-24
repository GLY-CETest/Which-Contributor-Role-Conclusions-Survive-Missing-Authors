#!/usr/bin/env python3
"""Read-only distribution integrity and recorded-result checks, not raw graph replay."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,sys,os,subprocess
ROOT=Path(__file__).resolve().parents[1]
PIN='795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--require-inputs',action='store_true');a=ap.parse_args()
 if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):ap.error('Assertions must be enabled')
 def check(name,row):
  rel=PurePosixPath(name)
  if rel.is_absolute() or '..' in rel.parts or '\\' in name:raise ValueError('Unsafe path '+name)
  p=ROOT.joinpath(*rel.parts)
  if p.is_symlink() or not p.resolve().is_relative_to(ROOT) or not p.is_file():raise ValueError('Missing/unsafe '+name)
  if p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:raise ValueError('Integrity mismatch '+name)
 d=json.loads((ROOT/'RELEASE_MANIFEST.json').read_text())
 paper=d['paper_sha256']
 for n,r in d['files'].items():check(n,r)
 if sha(ROOT/'paper.pdf')!=paper or sha(ROOT/'EXPECTED_SCIENTIFIC_INPUTS.json')!=PIN:raise ValueError('Wrong paper/input manifest identity')
 raw=json.loads((ROOT/'EXPECTED_SCIENTIFIC_INPUTS.json').read_text())['files'];present=0
 for n,r in raw.items():
  if (ROOT/n).exists():check(n,r);present+=1
  elif a.require_inputs:raise ValueError('Missing raw input '+n)
 bindings=json.loads((ROOT/'verification/RUN_FILE_BINDINGS.json').read_text())
 for row in bindings['records']:
  check('observed_run/'+row['path'],{'bytes':row['bytes'],'sha256':row['distributed_sha256']})
 r=subprocess.run([sys.executable,ROOT/'verification/check_paper_results.py','--run',ROOT/'observed_run'],capture_output=True,text=True)
 if r.returncode:raise ValueError('Recorded result check failed: '+r.stderr)
 print(json.dumps({'status':'passed','distributed_files_checked':len(d['files']),'input_paths_present':present,'input_paths_required':len(raw),'recorded_results_checked':True,'raw_graph_replay_performed':False,'paper_sha256':paper,'scope':'Byte integrity and retained numerical targets only; no scholarly or access certification.'},indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:print('FAIL:',e,file=sys.stderr);raise SystemExit(1)
