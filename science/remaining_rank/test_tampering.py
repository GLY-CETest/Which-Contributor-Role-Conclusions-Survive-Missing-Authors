#!/usr/bin/env python3
"""Portable standard-library mutation and path-safety tests for verify.py.

Uses only the explicit package and certificate directories. It first verifies
the untampered certificate, then checks 17 negative cases. It never mutates the
source certificate or any pinned input. A completed test receipt is published
only after every check passes.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import subprocess
import sys
import tempfile


class TestFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise TestFailure(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inside(child, parent):
    return child == parent or parent in child.parents


def run_tests(package, certdir, staging):
    verifier = package / 'science/remaining_rank/verify.py'
    require(verifier.is_file(), 'package lacks science/remaining_rank/verify.py')
    source_names = ('CERTIFICATE.json', 'SUMMARY.json')
    require(all((certdir / name).is_file() for name in source_names), 'certificate directory is incomplete')
    source_before = {name: sha(certdir / name) for name in source_names}
    verifier_before = sha(verifier)

    def invoke(pkg, certificate, destination):
        return subprocess.run(
            [sys.executable, '-I', str(verifier), '--package-root', str(pkg),
             '--cert-dir', str(certificate), '--out', str(destination)],
            cwd=staging, capture_output=True, text=True, timeout=300)

    # Validate the baseline before interpreting negative cases as tamper failures.
    baseline_out = staging / 'baseline_verification'
    baseline = invoke(package, certdir, baseline_out)
    require(baseline.returncode == 0 and (baseline_out / 'VERIFICATION.json').is_file(),
            'baseline certificate failed verification: ' + baseline.stderr.strip())
    baseline_receipt = json.loads((baseline_out / 'VERIFICATION.json').read_text(encoding='utf-8'))
    require(baseline_receipt.get('status') == 'passed', 'baseline verifier did not report passed')
    manifest_path = package / 'EXPECTED_SCIENTIFIC_INPUTS.json'
    manifest_before = sha(manifest_path)
    pins = json.loads(manifest_path.read_text(encoding='utf-8'))['files']
    require(len(pins) == 103, 'expected 103 pinned inputs')
    input_before = {relative: sha(package / relative) for relative in pins}
    require(all(input_before[r] == pin['sha256'] for r, pin in pins.items()), 'pinned input hash mismatch before tests')
    base = json.loads((certdir / 'CERTIFICATE.json').read_text(encoding='utf-8'))
    summary_base = json.loads((certdir / 'SUMMARY.json').read_text(encoding='utf-8'))
    cases = staging / 'cases'
    cases.mkdir()
    results = []

    def run_case(name, edit=None, summary_edit=None, duplicate_json=False):
        cert = copy.deepcopy(base)
        summary = copy.deepcopy(summary_base)
        if edit is not None:
            edit(cert)
        source = cases / name / 'certificate'
        source.mkdir(parents=True)
        body = json.dumps(cert, indent=2) + '\n'
        if duplicate_json:
            body = '{ "schema_version": 1, ' + body[1:]
        (source / 'CERTIFICATE.json').write_text(body, encoding='utf-8')
        # Rebind the certificate hash so substantive mutation cases cannot pass
        # merely because the verifier notices a stale outer digest.
        summary['certificate_sha256'] = sha(source / 'CERTIFICATE.json')
        if summary_edit is not None:
            summary_edit(summary)
        (source / 'SUMMARY.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        destination = cases / name / 'must_not_exist'
        proc = invoke(package, source, destination)
        require(proc.returncode != 0 and not destination.exists(),
                'tampered case accepted or left successful output: ' + name)
        results.append({'case': name, 'returncode': proc.returncode,
                        'successful_output_exists': False, 'stderr': proc.stderr.strip()})

    run_case('resource_pool', lambda c: c['graphs'][0]['resource_pools']['REP'].pop())
    run_case('departure_candidates', lambda c: next(r for r in c['graphs'][0]['departures'] if r['objects'])['objects'].pop())
    run_case('all6_demand', lambda c: c['graphs'][0]['all6_necessary'][0]['demand'].pop())
    run_case('capacity_bound', lambda c: c['graphs'][0]['subset_bounds'][0].update(gain_upper=c['graphs'][0]['subset_bounds'][0]['gain_upper'] - 1))
    run_case('selected_charged', lambda c: c['graphs'][0]['selected_charged_accounts'].pop())
    run_case('singleton_edge_omission', lambda c: c['graphs'][0]['singleton_edges'].pop())
    run_case('matching_account_reuse', lambda c: c['graphs'][0]['matching'][1].__setitem__(1, c['graphs'][0]['matching'][0][1]))
    run_case('cover_omission', lambda c: c['graphs'][0]['vertex_cover']['objects'].pop())
    run_case('complete_assignment', lambda c: next(pair for pair in c['graphs'][0]['complete_assignment'] if pair[1] is not None).__setitem__(1, None))
    run_case('attained_histogram', lambda c: c['graphs'][0]['attained_histogram'].update({'5': c['graphs'][0]['attained_histogram'].get('5', 0) + 1}))
    run_case('summary_upper', summary_edit=lambda s: s.update(full_domain_F_upper=s['full_domain_F_upper'] + 1))
    run_case('json_duplicate_key', duplicate_json=True)
    run_case('bool_instead_of_integer', lambda c: c.update(schema_version=True))

    # Distinct nonexistent child paths exercise the containment gates rather
    # than merely re-testing the preexisting-output gate. They are never written
    # by the verified checker; no existing package/certificate object is reused.
    forbidden_name = '.must-not-create-' + staging.name
    for name, destination, diagnostic in [
            ('output_inside_package', package / forbidden_name, 'outside the input package'),
            ('output_inside_certificate', certdir / forbidden_name, 'overlap the certificate directory'),
            ('output_exists', baseline_out, 'must not exist')]:
        before = destination.exists()
        require(name == 'output_exists' or not before, 'reserved negative-test path unexpectedly exists')
        proc = invoke(package, certdir, destination)
        require(proc.returncode != 0 and destination.exists() == before and diagnostic in proc.stderr,
                'unsafe output path accepted or wrong refusal gate: ' + name)
        results.append({'case': name, 'returncode': proc.returncode,
                        'new_output_created': False, 'stderr': proc.stderr.strip()})

    fake = cases / 'bad_manifest_package'
    fake.mkdir()
    (fake / 'EXPECTED_SCIENTIFIC_INPUTS.json').write_text('{"files":{}}\n', encoding='utf-8')
    destination = cases / 'bad_manifest_must_not_exist'
    proc = invoke(fake, certdir, destination)
    require(proc.returncode != 0 and not destination.exists(), 'mutated input manifest accepted')
    results.append({'case': 'input_manifest_tamper', 'returncode': proc.returncode,
                    'successful_output_exists': False, 'stderr': proc.stderr.strip()})

    require({name: sha(certdir / name) for name in source_names} == source_before, 'source certificate changed')
    require(sha(manifest_path) == manifest_before, 'source input manifest changed')
    require({relative: sha(package / relative) for relative in pins} == input_before, 'a pinned input changed')
    require(sha(verifier) == verifier_before, 'verifier changed during tests')
    require(len(results) == 17, 'unexpected test count')
    report = {
        'status': 'passed', 'test_script_sha256': sha(Path(__file__).resolve()),
        'verifier_sha256': verifier_before, 'tests': len(results), 'isolated_python': True,
        'baseline_verified': True, 'baseline_certificate_sha256': source_before['CERTIFICATE.json'],
        'baseline_summary_sha256': source_before['SUMMARY.json'],
        'baseline_certificate_unchanged': True, 'input_manifest_unchanged': True,
        'all_103_pinned_inputs_unchanged': True, 'rows': results}
    (staging / 'TAMPER_TESTS.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root', type=Path, required=True)
    ap.add_argument('--cert-dir', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    package = args.package_root.resolve()
    certdir = args.cert_dir.resolve()
    out = args.out.resolve()
    require(package.is_dir() and certdir.is_dir(), 'package and certificate directories must exist')
    require(not out.exists(), '--out must not exist')
    require(not inside(out, package) and not inside(package, out), '--out must be outside the input package')
    require(not inside(out, certdir) and not inside(certdir, out), '--out must not overlap the certificate directory')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.remaining-rank-tamper-', dir=out.parent) as temp:
        staging = Path(temp)
        report = run_tests(package, certdir, staging)
        require(not out.exists(), '--out appeared during tests')
        staging.rename(out)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (TestFailure, OSError, ValueError, KeyError, TypeError, IndexError, StopIteration, subprocess.TimeoutExpired) as exc:
        print('TAMPER TESTS FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(2)
