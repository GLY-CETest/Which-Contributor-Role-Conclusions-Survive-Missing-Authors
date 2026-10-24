#!/usr/bin/env python3
"""Adversarial certificate/input/output tests for the independent raw checker."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root',type=Path,required=True)
    ap.add_argument('--cert-dir',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();root=a.package_root.resolve();certdir=a.cert_dir.resolve();out=a.out.resolve();here=Path(__file__).resolve().parent
    assert not out.exists() and not a.out.is_symlink()
    assert not out.is_relative_to(root) and not out.is_relative_to(certdir)
    out.mkdir(parents=True)
    pins=json.loads((root/'EXPECTED_SCIENTIFIC_INPUTS.json').read_text())['files'];assert len(pins)==103
    original={rel:sha(root/rel) for rel in pins};assert all(original[r]==v['sha256'] for r,v in pins.items())
    baseline=json.loads((certdir/'CERTIFICATE.json').read_text())
    cert_before={name:sha(certdir/name) for name in ('CERTIFICATE.json','SUMMARY.json')}
    results=[]
    def rejected(label,script,args,expected,optimized=False):
        command=[sys.executable,'-I']+(['-O'] if optimized else [])+[str(here/script),*map(str,args)]
        p=subprocess.run(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=out)
        (out/(label+'.log')).write_text(p.stdout)
        assert p.returncode!=0,('TAMPER_ACCEPTED',label,p.stdout[-3000:])
        assert expected.lower() in p.stdout.lower(),('WRONG_FAILURE',label,expected,p.stdout[-3000:])
        results.append({'test':label,'rejected':True,'expected_reason_fragment':expected,'returncode':p.returncode})
    def mutation(label,edit):
        cert=copy.deepcopy(baseline);edit(cert)
        with tempfile.TemporaryDirectory(prefix='tamper-'+label+'-',dir=out) as tmp:
            tmp=Path(tmp);cp=tmp/'CERTIFICATE.json';cp.write_text(json.dumps(cert,indent=2)+'\n')
            summary={k:v for k,v in cert.items() if k!='rows'};summary['certificate_sha256']=sha(cp)
            (tmp/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
            target=out/('rejected-'+label)
            rejected(label,'verify.py',['--package-root',root,'--cert-dir',tmp,'--out',target],'CERTIFICATE_MISMATCH')
            assert not target.exists()
    def t(c): return next(r for r in c['rows'] if r['model']=='T')
    def p(c): return next(r for r in c['rows'] if r['model']=='P')
    mutation('denominator_USER',lambda c:t(c)['denominator'].__setitem__('counted_USER_accounts',t(c)['denominator']['counted_USER_accounts']+1))
    mutation('union_supply_recount',lambda c:t(c)['all_63_bounds'][0].__setitem__('supply',t(c)['all_63_bounds'][0]['supply']+1))
    mutation('selected_resource_duplicate',lambda c:p(c)['selected_certificate']['resource_objects'].append(p(c)['selected_certificate']['resource_objects'][0]))
    mutation('selected_free_account_removed',lambda c:p(c)['selected_certificate']['free_accounts'].pop())
    mutation('departure_singleton_removed',lambda c:next(d for d in t(c)['departures'] if d['positive_singleton_objects'])['positive_singleton_objects'].pop())
    mutation('entrant_removed',lambda c:p(c)['all6_necessary_candidates'].pop())
    def partial_OR(c):
        row=p(c);pull=set(row['resource_classes']['PULL_COMMENT']);reviews=set(row['resource_classes']['REVIEW'])
        for candidate in row['all6_necessary_candidates']:
            pid=candidate['required_or_pool_ids'].get('REV')
            if pid and pull.intersection(row['necessary_or_pool_catalog'][pid]) and reviews.intersection(row['necessary_or_pool_catalog'][pid]):
                row['necessary_or_pool_catalog'][pid]=[o for o in row['necessary_or_pool_catalog'][pid] if o not in pull]
                return
        raise AssertionError('No partial-OR fixture in first P row')
    mutation('P_REV_pool_omits_PullComments',partial_OR)
    mutation('P_false_certified_status',lambda c:c['models']['P'].__setitem__('status','STRICT_ORDER_BOUND_PENDING_AUDIT'))
    mutation('pooled_anchor_F',lambda c:c['models']['T'].__setitem__('anchor_F',c['models']['T']['anchor_F']+1))
    mutation('missing_P_row',lambda c:c['rows'].pop(1))
    mutation('duplicate_P_row',lambda c:c['rows'].append(copy.deepcopy(p(c))))
    # Private corruption fixture. Never modify bytes or modes through a source hard link.
    with tempfile.TemporaryDirectory(prefix='bad-input-',dir=out) as tmp:
        tmp=Path(tmp);pkg=tmp/'package';pkg.mkdir()
        for rel in ['EXPECTED_SCIENTIFIC_INPUTS.json',*sorted(pins)]:
            dst=pkg/rel;dst.parent.mkdir(parents=True,exist_ok=True);os.link(root/rel,dst)
        rel=min((r for r in pins if r.endswith('.json')),key=lambda r:pins[r]['bytes'])
        bad=pkg/rel;blob=bytearray(bad.read_bytes());blob[len(blob)//2]^=1;bad.unlink();bad.write_bytes(blob)
        assert sha(root/rel)==pins[rel]['sha256']
        rejected('producer_corrupt_input','produce.py',['--package-root',pkg,'--out',tmp/'producer_out'],'Input hash mismatch')
        rejected('checker_corrupt_input','verify.py',['--package-root',pkg,'--cert-dir',certdir,'--out',tmp/'checker_out'],'INPUT_PIN_MISMATCH')
        assert not (tmp/'producer_out').exists() and not (tmp/'checker_out').exists()
        # Output paths are guarded before hashes are read; use only this disposable package.
        rejected('producer_inside_inputs','produce.py',['--package-root',pkg,'--out',pkg/'illegal_output'],'outside')
        rejected('checker_inside_inputs','verify.py',['--package-root',pkg,'--cert-dir',certdir,'--out',pkg/'illegal_output'],'outside')
        assert not (pkg/'illegal_output').exists()
    rejected('producer_no_overwrite','produce.py',['--package-root',root,'--out',certdir],'exists')
    rejected('checker_no_overwrite','verify.py',['--package-root',root,'--cert-dir',certdir,'--out',out],'overwrite')
    rejected('producer_no_optimized_python','produce.py',['--package-root',root,'--out',out/'optimized_producer'],'assertions',True)
    rejected('checker_no_optimized_python','verify.py',['--package-root',root,'--cert-dir',certdir,'--out',out/'optimized_checker'],'assertions',True)
    dangling=out/'dangling_output';dangling.symlink_to(out/'absent_target')
    rejected('producer_dangling_output','produce.py',['--package-root',root,'--out',dangling],'exists')
    rejected('checker_dangling_output','verify.py',['--package-root',root,'--cert-dir',certdir,'--out',dangling],'overwrite')
    assert not (out/'absent_target').exists()
    after={rel:sha(root/rel) for rel in pins};assert original==after
    assert cert_before=={name:sha(certdir/name) for name in cert_before}
    summary={'decision':'PASS','tests':results,'tests_rejected':len(results),'row_mutations_rehashed_outer_summary':True,
             'all_103_original_inputs_unchanged':True,'baseline_certificate_unchanged':True,
             'all_mutations_confined_to_private_copies':True,'P_family_not_expanded':True,
             'producer_sha256':sha(here/'produce.py'),'verifier_sha256':sha(here/'verify.py')}
    (out/'TAMPER_RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
