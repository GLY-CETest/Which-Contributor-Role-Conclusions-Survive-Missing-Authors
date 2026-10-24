"""Stored-evidence schema tests only; never imports package replay/graph code."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'science/code/ranking_summary.py'
spec = importlib.util.spec_from_file_location('new_ranking_summary_under_test', MODULE)
summary_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary_module)
ORIGIN = 'derived_from_stored_evidence_without_raw_graph_replay'


def stored_evidence():
    return {key: (ROOT / path if root == 'package' else ROOT / 'observed_run' / path).read_bytes()
            for key, (root, path) in summary_module.DEFAULT_LOCATIONS.items()}


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = stored_evidence()
        cls.rows = summary_module.build_current_summary(cls.evidence, evidence_origin=ORIGIN)

    def check_rejected(self, mutate):
        rows = deepcopy(self.rows)
        mutate(rows)
        with self.assertRaises(ValueError):
            summary_module.validate_current_summary(rows, self.evidence, evidence_origin=ORIGIN)

    def test_nine_relations_and_status_counts(self):
        self.assertEqual(tuple((x['A'], x['B']) for x in self.rows), summary_module.PAIRS)
        self.assertEqual(Counter(x['current_status'] for x in self.rows),
                         {'strict_order_certified': 3, 'reversal_attained': 5, 'unresolved': 1})
        self.assertEqual(self.rows[-1]['decisive_evidence'], None)

    def test_exact_repairs_and_legacy_preserved(self):
        self.assertEqual(self.rows[1]['upper_B_minus_A'], -18)
        self.assertEqual(self.rows[1]['legacy']['upper_B_minus_A'], 89)
        self.assertEqual(self.rows[3]['budget'], 808)
        self.assertEqual((self.rows[3]['attained_A'], self.rows[3]['attained_B']), (1164, 1165))
        self.assertEqual(self.rows[5]['budget'], 282)
        self.assertEqual((self.rows[5]['attained_A'], self.rows[5]['attained_B']), (622, 623))
        self.assertEqual([r['legacy'] for r in self.rows], json.loads(self.evidence['legacy_rows']))

    def test_aliases_decisive_evidence_and_no_minimum_claim(self):
        for r in self.rows:
            w, b = r['current_witness'], r['current_bound']
            self.assertEqual(r['status'], r['current_status'])
            self.assertEqual(r['upper_B_minus_A'], b['upper_B_minus_A'])
            for k in ('attained_A', 'attained_B', 'budget'):
                self.assertEqual(r[k], w[k])
            self.assertEqual(w['budget_kind'], 'sufficient')
            self.assertFalse(r['minimum_ranking_budget_claimed'])
            self.assertFalse(b['sharpness_claimed'])
            self.assertEqual(r['evidence_origin'], ORIGIN)
            self.assertFalse(r['summary_builder_performs_raw_graph_evaluation'])
            if r['current_status'] == 'strict_order_certified':
                self.assertEqual(r['decisive_evidence'], 'current_bound')
                self.assertLess(b['upper_B_minus_A'], 0)
            elif r['current_status'] == 'reversal_attained':
                self.assertEqual(r['decisive_evidence'], 'current_witness')
                self.assertGreater(w['attained_B'], w['attained_A'])

    def test_all_source_paths_and_hashes_bind_actual_stored_bytes(self):
        expected = {(root, path): sha256(self.evidence[k]).hexdigest()
                    for k, (root, path) in summary_module.DEFAULT_LOCATIONS.items()}
        def walk(value):
            if isinstance(value, dict):
                if {'root', 'path', 'sha256', 'selector'} <= value.keys():
                    self.assertEqual(value['sha256'], expected[value['root'], value['path']])
                for v in value.values():
                    walk(v)
            elif isinstance(value, list):
                for v in value:
                    walk(v)
        walk(self.rows)

    def test_current_witness_budget_counts(self):
        canonical = json.loads(self.evidence['canonical_assignment'])
        extension = json.loads(self.evidence['extension'])
        self.assertEqual(sum(v != -1 for g in canonical['rows'] for v in g['complete_assignment'].values()), 808)
        self.assertEqual(sum(v != -1 for g in extension['graphs'] for v in g['complete_assignment'].values()), 282)

    def test_figure_consumer_semantic_projection_unchanged(self):
        original = json.loads((ROOT / 'observed_run/ranking/PRE_RESOURCE_R_ADJACENT_NINE.json').read_text())
        # Same list/order/current_status and the eager status fallback still exists.
        for before, after in zip(original, self.rows):
            self.assertEqual((before['A'], before['B'], before['current_status']),
                             (after['A'], after['B'], after['current_status']))
            after = dict(after, reporting_status=after['current_status'])
            self.assertEqual(after.get('reporting_status', after['status']), before['current_status'])
        canonical = json.loads(self.evidence['canonical_assignment'])
        # Root renderer reads the canonical JSON copied by reproduce.py; no plot code executes here.
        self.assertEqual(canonical['counts'], {'base_role1': 632, 'base_role4': 90,
                                             'base_role8': 14, 'base_issue': 18, 'extension_issue': 54})
        self.assertEqual((canonical['final_histogram']['48'], canonical['final_histogram']['34']),
                         (1164, 1165))

    def test_wrong_current_alias_rejected(self):
        self.check_rejected(lambda r: r[3].update(budget=754))

    def test_stale_current_witness_rejected(self):
        def mutate(r):
            r[5]['current_witness'].update(attained_A=654, attained_B=523, budget=150)
            r[5].update(attained_A=654, attained_B=523, budget=150)
        self.check_rejected(mutate)

    def test_nonnegative_certification_rejected(self):
        def mutate(r):
            r[1]['current_bound']['upper_B_minus_A'] = 89
            r[1]['upper_B_minus_A'] = 89
        self.check_rejected(mutate)

    def test_source_hash_or_path_mismatch_rejected(self):
        self.check_rejected(lambda r: r[3]['current_witness']['source'].update(sha256='0' * 64))
        self.check_rejected(lambda r: r[3]['current_witness']['source'].update(path='other.json'))

    def test_pair_missing_duplicated_reordered_or_extra_rejected(self):
        for mutate in (lambda r: r.pop(), lambda r: r.append(deepcopy(r[0])),
                       lambda r: r.__setitem__(1, deepcopy(r[0])), lambda r: r.reverse()):
            self.check_rejected(mutate)

    def test_corrupted_assignment_budget_rejected(self):
        evidence = dict(self.evidence)
        x = json.loads(evidence['extension'])
        for graph in x['graphs']:
            found = next((o for o, v in graph['complete_assignment'].items() if v != -1), None)
            if found is not None:
                graph['complete_assignment'][found] = -1
                break
        evidence['extension'] = json.dumps(x).encode()
        with self.assertRaises(ValueError):
            summary_module.build_current_summary(evidence, evidence_origin=ORIGIN)

    def test_corrupted_input_pair_order_rejected(self):
        evidence = dict(self.evidence)
        evidence['legacy_rows'] = json.dumps(list(reversed(json.loads(evidence['legacy_rows'])))).encode()
        with self.assertRaises(ValueError):
            summary_module.build_current_summary(evidence, evidence_origin=ORIGIN)

    def test_source_bytes_hash_tracks_whitespace(self):
        evidence = dict(self.evidence)
        evidence['typed'] += b'\n'
        rows = summary_module.build_current_summary(evidence, evidence_origin=ORIGIN)
        self.assertNotEqual(rows[1]['current_bound']['source']['sha256'],
                            self.rows[1]['current_bound']['source']['sha256'])
        self.assertEqual(rows[1]['upper_B_minus_A'], -18)

    def test_no_mutation_of_evidence_or_legacy_rows(self):
        evidence = dict(self.evidence)
        a = summary_module.build_current_summary(evidence, evidence_origin=ORIGIN)
        a[0]['legacy']['status'] = 'modified'
        self.assertEqual(evidence, self.evidence)
        b = summary_module.build_current_summary(evidence, evidence_origin=ORIGIN)
        self.assertEqual(b, self.rows)

    def test_explicit_origin_and_safe_root_required(self):
        with self.assertRaises(ValueError):
            summary_module.build_current_summary(self.evidence, evidence_origin='passed')
        locations = dict(summary_module.DEFAULT_LOCATIONS)
        locations['typed'] = ('run', '../wrong.json')
        with self.assertRaises(ValueError):
            summary_module.build_current_summary(self.evidence, evidence_origin=ORIGIN, source_locations=locations)

    def test_runtime_mode_is_labeled_without_claiming_builder_replay(self):
        rows = summary_module.build_current_summary(self.evidence, evidence_origin='current_pipeline_evidence')
        self.assertTrue(all(r['evidence_origin'] == 'current_pipeline_evidence' for r in rows))
        self.assertTrue(all(not r['summary_builder_performs_raw_graph_evaluation'] for r in rows))
        self.assertNotIn('injective_raw', sys.modules)
        self.assertNotIn('object_evaluator', sys.modules)
        self.assertNotIn('replay_ranking_extension', sys.modules)


if __name__ == '__main__':
    unittest.main(verbosity=2)
