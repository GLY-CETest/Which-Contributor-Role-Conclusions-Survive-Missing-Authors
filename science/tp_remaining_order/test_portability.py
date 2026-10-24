#!/usr/bin/env python3
"""Full fixed-corpus relocation regression; no old report serves as oracle."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root',type=Path,required=True)
    ap.add_argument('--baseline-cert-dir',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();root=a.package_root.resolve();baseline=a.baseline_cert_dir.resolve();out=a.out.resolve()
    assert not out.exists() and not a.out.is_symlink()
    assert not out.is_relative_to(root) and not out.is_relative_to(baseline)
    here=Path(__file__).resolve().parent
    codehash={name:sha(here/name) for name in ('produce.py','verify.py')}
    pins=json.loads((root/'EXPECTED_SCIENTIFIC_INPUTS.json').read_text())['files']
    assert len(pins)==103
    before={rel:sha(root/rel) for rel in pins}
    assert all(before[rel]==p['sha256'] for rel,p in pins.items())
    out.mkdir(parents=True)
    cold=out/'stripped_package'
    cold.mkdir()
    # Hard links save space. No writes/chmod are performed on linked inputs.
    for rel in ['EXPECTED_SCIENTIFIC_INPUTS.json',*sorted(pins)]:
        dst=cold/rel;dst.parent.mkdir(parents=True,exist_ok=True);os.link(root/rel,dst)
    tools=out/'standalone_tools';tools.mkdir()
    for name in ('produce.py','verify.py'):shutil.copyfile(here/name,tools/name)
    moved=out/'moved inputs with spaces';cold.rename(moved)
    cwd=out/'unrelated working directory';cwd.mkdir()
    cert=out/'relocated_certificate';check=out/'relocated_check'
    def run(name,args,log):
        p=subprocess.run([sys.executable,'-I',str(tools/name),*map(str,args)],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (out/log).write_text(p.stdout);assert p.returncode==0,p.stdout[-5000:]
    run('produce.py',['--package-root',moved,'--out',cert],'producer.log')
    run('verify.py',['--package-root',moved,'--cert-dir',cert,'--out',check],'verifier.log')
    matches={name:sha(cert/name)==sha(baseline/name) for name in ('CERTIFICATE.json','SUMMARY.json')}
    assert all(matches.values())
    result=json.loads((check/'VERIFICATION.json').read_text());assert result['decision']=='PASS'
    assert result['model_graph_rows']==200 and result['subset_bounds_bound']==12600
    after={rel:sha(root/rel) for rel in pins};assert before==after
    assert codehash=={name:sha(here/name) for name in codehash}
    assert len([p for p in moved.rglob('*') if p.is_file()])==104
    summary={'decision':'PASS','stripped_pinned_files':103,'additional_input_manifest_files':1,
             'runtime_code_files':['produce.py','verify.py'],'old_reports_or_scientific_code_copied':False,
             'renamed_package_before_run':True,'paths_with_spaces_tested':True,'unrelated_cwd':True,'python_isolated_mode':True,
             'byte_identical_scientific_outputs':matches,'model_graph_rows':200,'subset_bounds':12600,
             'input_hashes_before_after_equal':True,'model_status':result['model_status'],
             'certificate_sha256':sha(cert/'CERTIFICATE.json'),'summary_sha256':sha(cert/'SUMMARY.json'),
             'verification_sha256':sha(check/'VERIFICATION.json'),'runtime_code_sha256':codehash,
             'hardlinked_inputs_read_only_by_test':True}
    (out/'PORTABILITY_RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
