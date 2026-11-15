#!/usr/bin/env python3
"""Compare a fresh domain-sensitivity run with the distributed JSON results."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', choices=('budget', 'population'), required=True)
    parser.add_argument('--actual', type=Path, required=True)
    args = parser.parse_args()
    retained = Path(__file__).resolve().parent / args.experiment / 'results'
    expected_names = sorted(path.name for path in retained.glob('*.json'))
    if not expected_names:
        parser.error('No retained JSON result files found')
    for name in expected_names:
        expected = json.loads((retained / name).read_text(encoding='utf-8'))
        actual = json.loads((args.actual / name).read_text(encoding='utf-8'))
        if args.experiment == 'budget' and name == 'RESULTS.json':
            expected.pop('seconds', None)
            actual.pop('seconds', None)
        if actual != expected:
            raise SystemExit(f'FAIL: {args.experiment}/{name} differs')
    print(f'PASS: {args.experiment}, {len(expected_names)} JSON results agree'
          ' (elapsed seconds excluded)')


if __name__ == '__main__':
    main()
