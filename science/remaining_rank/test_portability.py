#!/usr/bin/env python3
"""Stdlib end-to-end portability and input-integrity regression for this stage."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inside(child, parent):
    return child == parent or parent in child.parents


def check_pins(root, pins):
    actual = []
    for rel, pin in sorted(pins.items()):
        path = root / rel
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], rel
        actual.append([rel, pin['bytes'], pin['sha256']])
    return hashlib.sha256(json.dumps(actual, separators=(',', ':')).encode()).hexdigest()


def minimal_copy(root, dest, pins):
    dest.mkdir(parents=True, exist_ok=False)
    shutil.copy2(root / 'EXPECTED_SCIENTIFIC_INPUTS.json', dest / 'EXPECTED_SCIENTIFIC_INPUTS.json')
    for rel in sorted(pins):
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(root / rel, target)
        except OSError:
            shutil.copy2(root / rel, target)
    code = dest / 'science/remaining_rank'
    code.mkdir(parents=True, exist_ok=True)
    for name in ('produce.py', 'verify.py', 'SCHEMA.md'):
        shutil.copy2(root / 'science/remaining_rank' / name, code / name)
    assert not (dest / 'observed_run').exists()
    assert not (dest / 'science/reference/ranking_extension').exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run regression with assertions enabled')
    root, out = args.package_root.resolve(), args.out.resolve()
    assert root.is_dir() and not out.exists() and not inside(out, root) and not inside(root, out)
    pins = json.loads((root / 'EXPECTED_SCIENTIFIC_INPUTS.json').read_text())['files']
    before = check_pins(root, pins)
    code_before = {n: sha(root / 'science/remaining_rank' / n) for n in ('produce.py', 'verify.py')}
    out.mkdir(parents=True)
    foreign = out / 'unrelated_working_directory'
    foreign.mkdir()
    stages = []

    def run(name, package, script, dest, cert=None, succeeds=True, optimized=False):
        command = [sys.executable, '-O' if optimized else '-I',
                   str(package / 'science/remaining_rank' / script), '--package-root', str(package)]
        if cert is not None:
            command += ['--cert-dir', str(cert)]
        command += ['--out', str(dest)]
        start = time.monotonic()
        proc = subprocess.run(command, cwd=foreign, capture_output=True, text=True, timeout=300,
                              env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        (out / (name + '.log')).write_text(proc.stdout + '\nSTDERR\n' + proc.stderr)
        assert (proc.returncode == 0) == succeeds, (name, proc.returncode, proc.stderr)
        if succeeds:
            assert dest.is_dir()
        elif name != 'reject_existing_output':
            assert not dest.exists(), (name, 'failure left output')
        stages.append({'name': name, 'exit_code': proc.returncode, 'expected_success': succeeds,
                       'elapsed_seconds': round(time.monotonic() - start, 3)})

    original = out / 'original_production'
    original_verify = out / 'original_verification'
    run('original_producer', root, 'produce.py', original)
    run('original_checker', root, 'verify.py', original_verify, original)
    relocated = out / 'relocated_package' / 'role-reproduction'
    minimal_copy(root, relocated, pins)
    moved = out / 'relocated_production'
    moved_verify = out / 'relocated_verification'
    run('relocated_producer', relocated, 'produce.py', moved)
    run('relocated_checker', relocated, 'verify.py', moved_verify, moved)
    for name in ('CERTIFICATE.json', 'SUMMARY.json'):
        assert (original / name).read_bytes() == (moved / name).read_bytes(), 'Relocation changed ' + name
    assert (original_verify / 'VERIFICATION.json').read_bytes() == (moved_verify / 'VERIFICATION.json').read_bytes()
    # Exercise assertions-disabling rejection in the producer. Verifier uses
    # explicit require() checks and does not depend on Python assertions.
    run('reject_optimized_producer', relocated, 'produce.py', out / 'optimized_output', succeeds=False, optimized=True)
    original_digests = {n: sha(original / n) for n in ('CERTIFICATE.json', 'SUMMARY.json')}
    run('reject_existing_output', root, 'produce.py', original, succeeds=False)
    assert original_digests == {n: sha(original / n) for n in original_digests}
    run('reject_package_output', relocated, 'produce.py', relocated / 'forbidden_output', succeeds=False)
    broken = out / 'mutated_input_package' / 'role-reproduction'
    minimal_copy(root, broken, pins)
    graph_rel = next(r for r in sorted(pins) if r.startswith('science/inputs/graphs/'))
    target = broken / graph_rel
    blob = target.read_bytes()
    target.unlink()  # Break the hard link BEFORE mutation; original bytes cannot be changed.
    target.write_bytes(blob + b'\n')
    assert sha(root / graph_rel) == pins[graph_rel]['sha256']
    run('reject_corrupt_input_producer', broken, 'produce.py', out / 'bad_input_production', succeeds=False)
    run('reject_corrupt_input_checker', broken, 'verify.py', out / 'bad_input_verification', original, succeeds=False)
    after = check_pins(root, pins)
    assert before == after
    assert code_before == {n: sha(root / 'science/remaining_rank' / n) for n in code_before}
    summary = json.loads((original / 'SUMMARY.json').read_text())
    cert = json.loads((original / 'CERTIFICATE.json').read_text())
    dep_edges = sum(len(e['objects']) for row in cert['graphs'] for e in row['departures'])
    assert dep_edges == 10705 and summary['singleton_edges'] - dep_edges == 1764
    assert summary['maximum_bracket'] == {'lower_attained': -54, 'upper_safe': -45}
    report = {'status': 'passed', 'pinned_inputs': len(pins), 'input_inventory_before_sha256': before,
              'input_inventory_after_sha256': after, 'all_input_bytes_unchanged': True,
              'minimal_relocation_has_no_old_reports': True, 'relocated_outputs_byte_identical': True,
              'production_summary': summary,
              'singleton_edge_breakdown': {'DEV_MER_departure': dep_edges, 'new_all6': summary['singleton_edges'] - dep_edges,
                                           'total': summary['singleton_edges']},
              'input_tamper': {'input_path': graph_rel, 'method': 'unlink copied hard link then append newline to separate copy',
                               'original_unchanged': True, 'both_programs_rejected': True},
              'code_sha256': code_before, 'stages': stages}
    (out / 'PORTABILITY_TEST_REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
