#!/usr/bin/env python3
"""Explicitly acquire pinned inputs; no overwrite, no implicit download by reproduce.py."""
from pathlib import Path
import argparse,hashlib,json,os,sys,tempfile,urllib.request
ROOT=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def valid(p,row):return p.is_file() and p.stat().st_size==row['bytes'] and sha(p.read_bytes())==row['sha256']
def install(dest,data):
 dest.parent.mkdir(parents=True,exist_ok=True)
 name=None
 try:
  with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.input-',suffix='.tmp',delete=False) as f:
   name=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
  # Hard-linking a verified temporary file is atomic and refuses an existing destination.
  os.link(name,dest)
 finally:
  if name is not None:name.unlink(missing_ok=True)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check-only',action='store_true');ap.add_argument('--from-package',type=Path,help='Reuse verified bytes from an existing complete package without network');a=ap.parse_args()
 if sys.version_info<(3,10):ap.error('Python >=3.10 required')
 entries=json.loads((ROOT/'INPUT_DOWNLOADS.json').read_text())['entries']
 dests=[(ROOT/n,row) for row in entries for n in row['destinations']]
 bad=[str(p.relative_to(ROOT)) for p,row in dests if p.exists() and not valid(p,row)]
 missing=[str(p.relative_to(ROOT)) for p,row in dests if not p.exists()]
 if bad:raise RuntimeError('Existing input differs; no files overwritten: '+', '.join(bad))
 print(f'Input status: {len(dests)-len(missing)}/{len(dests)} destination files verified; {len(missing)} missing.')
 if a.check_only:
  if missing:print('Inputs are incomplete. Run download_inputs.py explicitly before reproduce.py.');return 2
  print('All input SHA256 values match.');return 0
 fetched=reused=installed=0
 try:
  for row in entries:
   targets=[ROOT/n for n in row['destinations']]
   if all(p.exists() for p in targets):continue
   present=next((p for p in targets if p.exists()),None)
   if present is not None:data=present.read_bytes();reused+=1
   elif a.from_package:
    source=a.from_package.resolve()/row['destinations'][0]
    data=source.read_bytes();reused+=1
   else:
    with urllib.request.urlopen(row['url'],timeout=120) as response:data=response.read()
    fetched+=1
   if len(data)!=row['bytes'] or sha(data)!=row['sha256']:raise RuntimeError('Acquired size/SHA256 mismatch: '+row['upstream_path'])
   for dest in targets:
    if dest.exists():
     if not valid(dest,row):raise RuntimeError('Destination changed concurrently; refusing overwrite: '+str(dest))
    else:
     install(dest,data);installed+=1
   print('Verified:',row['upstream_path'])
  missing=[str(p.relative_to(ROOT)) for p,row in dests if not valid(p,row)]
  if missing:raise RuntimeError('Input validation incomplete: '+', '.join(missing))
  print(f'COMPLETE: 102 unique inputs / 103 destinations verified; fetched={fetched}, reused={reused}, installed={installed}.')
  print('Now run: python reproduce.py --out ../reproduction-output --figures')
  return 0
 except BaseException:
  left=sum(not p.exists() for p,row in dests)
  print(f'INCOMPLETE: {left} destinations still missing. Verified completed inputs are retained; rerun to resume. No numerical reproduction PASS is asserted.',file=sys.stderr)
  raise
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as e:print('ERROR:',e,file=sys.stderr);raise SystemExit(1)
