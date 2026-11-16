"""Gate B regression: generated synthetic graphs only, never empirical inputs.

All masks here really satisfy Gate A 5% rules.  Private holdout is used ONLY by
the TEST to reconstruct the previously known part while natural M is external;
this consistency construction is not a claim of historical ground truth.
"""
import copy
import hashlib
import itertools
import json
import unittest
import zlib
from unittest import mock

import independent_raw
import mask_checker
import mask_generator
import masked_production
import masked_raw
import minimal_methods
from test_mask_generation import Fixture, COMMIT, SEED

BITS = {'DEV': 1, 'REP': 2, 'MER': 4, 'REV': 8, 'COM': 16, 'CHE': 32}


class MaskedAdapterTests(unittest.TestCase):
    assignments_checked = 0
    recovery_checks = 0

    @classmethod
    def tearDownClass(cls):
        print('MASKED_ADAPTER_SYNTHETIC_COUNTS ' + json.dumps({
            'full_domain_assignments_checked': cls.assignments_checked,
            'known_part_recovery_consistency_checks': cls.recovery_checks}, sort_keys=True))

    def product(self, fixture, scheme='C-object', seed=SEED):
        blob, manifest = fixture.compile()
        product = mask_generator.generate(mask_generator.build_context(blob, manifest), COMMIT, scheme, seed)
        self.assertEqual(mask_checker.verify(blob, manifest, COMMIT, scheme, seed, product)['status'], 'pass')
        return blob, manifest, product

    def compile(self, blob, manifest, product):
        return (masked_production.compile_masked(blob, manifest, product['mask']),
                masked_raw.compile_masked(blob, manifest, product['mask']))

    def exercise(self, fixture, scheme='C-object', seed=SEED):
        blob, manifest, product = self.product(fixture, scheme, seed)
        snapshot = copy.deepcopy((manifest, product))
        graph_snapshot = copy.deepcopy((fixture.a, fixture.n, fixture.e))
        source_hash = hashlib.sha256(blob).hexdigest()
        prod, raw = self.compile(blob, manifest, product)
        original = independent_raw.RawSlice(blob, manifest)
        self.assertIsInstance(prod, minimal_methods.CompiledSlice)
        self.assertIsInstance(raw, independent_raw.RawSlice)
        self.assertFalse(hasattr(raw, 'raw'))
        self.assertFalse(hasattr(raw, 'nodes'))
        self.assertEqual(prod.missing, raw.missing)
        self.assertEqual(prod.natural_missing, original.missing)
        self.assertEqual(prod.newly_masked, raw.newly_masked)
        self.assertEqual(prod.original_exact_input_gate, manifest['eligibility']['exact_input_gate'])
        self.assertEqual(raw.original_exact_input_gate, prod.original_exact_input_gate)
        removed = set(product['mask']['masked_AUTHORS_edge_indices'])
        expected_edges = tuple((e['srcIndex'], e['dstIndex'], e['address'][2])
            for i, e in enumerate(fixture.e) if i in manifest['role_edge_indices'] and i not in removed)
        self.assertEqual(raw.edges, expected_edges)
        self.assertEqual(raw.surviving_role_edge_indices, prod.surviving_role_edge_indices)
        for o in prod.newly_masked:
            self.assertFalse(prod.known[o])
            self.assertFalse(raw.authors[o])
            self.assertFalse(any(t == o and rel == 'AUTHORS' for _, t, rel in raw.edges))
        for model in ('R', 'T', 'P'):
            self.assertEqual(prod.population(model), original.population(model))
            self.assertEqual(raw.population(model), original.population(model))
            self.assertEqual(prod.identity(model), raw.identity(model))
            audit = minimal_methods.audit_simple(prod, model)
            for values in itertools.product([-1] + sorted(raw.population(model)), repeat=len(raw.missing)):
                assignment = dict(zip(raw.missing, values))
                expected = raw.evaluate(model, assignment)
                observed = prod.evaluate(model, assignment)
                self.assertEqual(observed, {u: sum(BITS[r] for r in roles) for u, roles in expected.items()})
                scores = independent_raw.scores(expected)
                self.assertEqual(minimal_methods.objectives(observed), scores)
                for query, score in scores.items():
                    for layer in ('L0', 'L1'):
                        self.assertLessEqual(audit['queries'][query][layer]['lower'], score)
                        self.assertGreaterEqual(audit['queries'][query][layer]['upper'], score)
                for u, roles in observed.items():
                    self.assertFalse(audit['floor_profiles'][u] & ~roles)
                    self.assertFalse(roles & ~audit['ceiling_profiles'][u])
                type(self).assignments_checked += 1
            recovery = dict.fromkeys(original.missing, -1)
            for entry in product['private_holdout']['entries']:
                recovery[entry['object_index']] = entry['completion_representative'][model]
            # Only masked-known-part consistency, with SAME external natural-M assignment.
            self.assertEqual(raw.evaluate(model, recovery), original.evaluate(model, dict.fromkeys(original.missing, -1)))
            type(self).recovery_checks += 1
        self.assertEqual((manifest, product), snapshot)
        self.assertEqual((fixture.a, fixture.n, fixture.e), graph_snapshot)
        self.assertEqual(hashlib.sha256(blob).hexdigest(), source_hash)
        return prod, raw, product

    def test_original_fixed_U_retains_sole_incidence_authors(self):
        f = Fixture(mentions=False)
        for n in range(20):
            user = len(f.a)
            f.a.append(['sourcecred', 'github', 'USERLIKE', 'USER', 'sole'+str(n)])
            f.n.append({'index': user})
            f.users.append(user)
            f.object('ISSUE', (user,))
        prod, raw, product = self.exercise(f)
        hidden_author = product['private_holdout']['entries'][0]['author_index']
        self.assertIn(hidden_author, prod.population('R'))
        self.assertIn(hidden_author, raw.population('T'))
        self.assertFalse(any(hidden_author == s for s, _, _ in raw.edges))

    def test_natural_M_duplicate_AUTHORS_parallel_reactions(self):
        f = Fixture(); u, v, _ = f.users
        natural = f.object('ISSUE')
        for _ in range(20):
            issue = f.object('ISSUE', (u,))
            f.edge(u, issue, 'AUTHORS')
            f.edge(v, issue, 'REACTS'); f.edge(v, issue, 'REACTS')
        prod, raw, product = self.exercise(f)
        self.assertEqual(prod.natural_missing, (natural,))
        self.assertEqual(len(raw.missing), 2)
        self.assertEqual(len(product['mask']['masked_AUTHORS_edge_indices']), 2)
        self.assertEqual(sum(rel == 'REACTS' for _, _, rel in raw.edges), 40)

    def test_parent_and_comment_both_hidden_same_mask_all_models(self):
        f = Fixture(); u, v, _ = f.users
        parent = f.object('PULL', (v,))
        for _ in range(20):
            c = f.object('COMMENT', (u,))
            f.edge(c, parent, 'HAS_PARENT'); f.edge(v, c, 'REACTS')
        prod, raw, product = self.exercise(f, 'C-pair')
        self.assertIn(parent, prod.newly_masked)
        comment = product['mask']['selected_pairs'][0][0]
        self.assertEqual(prod.parents[comment], frozenset({parent}))
        self.assertEqual(raw.parent[comment], {parent})
        same = {parent: u, comment: u}; different = {parent: v, comment: u}
        self.assertTrue(prod.evaluate('P', same)[u] & minimal_methods.DEV)
        self.assertTrue(prod.evaluate('P', different)[u] & minimal_methods.REV)

    def test_known_BOT_holdout_maps_external_only_in_TP(self):
        f = Fixture(); user, _, bot = f.users
        for _ in range(20):
            issue = f.object('ISSUE', (bot,))
            c = f.object('COMMENT', (user,)); f.edge(c, issue, 'HAS_PARENT')
            f.edge(user, issue, 'REACTS')
        prod, raw, product = self.exercise(f, 'C-pair')
        bot_entries = [e for e in product['private_holdout']['entries'] if e['author_type'] == 'BOT']
        self.assertEqual(len(bot_entries), 1)
        self.assertEqual(bot_entries[0]['completion_representative'], {'R': bot, 'T': -1, 'P': -1})
        self.assertIn(bot, raw.accounts)
        for model in ('T', 'P'):
            with self.assertRaises(ValueError): raw.evaluate(model, dict.fromkeys(raw.missing, bot))
            with self.assertRaises(ValueError): prod.evaluate(model, dict.fromkeys(prod.missing, bot))

    def test_original_multi_known_unchanged_and_gate_not_upgraded(self):
        f = Fixture(); u, v, bot = f.users
        multi = f.object('ISSUE', (u, bot))
        comment = f.object('COMMENT', (u,)); f.edge(comment, multi, 'HAS_PARENT')
        for _ in range(20): f.object('PULL', (v,))
        prod, raw, product = self.exercise(f)
        self.assertEqual(prod.known[multi], frozenset({u, bot}))
        self.assertEqual(raw.authors[multi], {u, bot})
        self.assertEqual(prod.original_exact_input_gate, 'REVIEW_MULTI')
        self.assertNotIn(multi, product['mask']['newly_masked_indices'])

    def test_neutral_no_parent_comment_and_zero_mask(self):
        f = Fixture(); u, v, _ = f.users
        for _ in range(20):
            c = f.object('COMMENT', (u,)); f.edge(v, c, 'REACTS')
        prod, raw, _ = self.exercise(f)
        for model in ('R', 'T', 'P'):
            self.assertFalse(prod.evaluate(model, dict.fromkeys(prod.missing, u))[u])
            self.assertEqual(raw.evaluate(model, dict.fromkeys(raw.missing, u))[u], set())
        g = Fixture(); g.object('COMMENT')
        zero, _, _ = self.exercise(g)
        self.assertEqual(zero.newly_masked, ())

    def test_shared_parent_pair_endpoint_union_and_merged_commit(self):
        f = Fixture(); u, v, _ = f.users
        parent = f.object('PULL', (u,))
        commit = f.object('COMMIT', (u,)); f.edge(parent, commit, 'MERGED_AS')
        for _ in range(40):
            c = f.object('COMMENT', (v,)); f.edge(c, parent, 'HAS_PARENT'); f.edge(c, parent, 'HAS_PARENT')
        prod, raw, product = self.exercise(f, 'C-pair')
        self.assertEqual(len(prod.newly_masked), 3)
        self.assertIn(commit, prod.merged)
        self.assertIn(commit, raw.merge_targets)
        self.assertEqual(product['mask']['counts']['pair_endpoint_duplicates_removed'], 1)

    def test_all_six_prespecified_masks_and_identity_model_separation(self):
        f = Fixture(); u = f.users[0]; p = f.object('REVIEW', (u,))
        for _ in range(20):
            c = f.object('COMMENT', (u,)); f.edge(c, p, 'HAS_PARENT')
        keys = set()
        for scheme in mask_generator.SCHEMES:
            for seed in mask_generator.SEEDS:
                prod, _, _ = self.exercise(f, scheme, seed)
                for model in ('R', 'T', 'P'): keys.add(prod.identity(model)['input_identity_sha256'])
        self.assertEqual(len(keys), 18)

    def test_reject_malformed_mask_whole_slot_and_domain_drift(self):
        f = Fixture(); u = f.users[0]; f.object('ISSUE')
        for _ in range(20):
            issue = f.object('ISSUE', (u,)); f.edge(u, issue, 'AUTHORS')
        blob, manifest, product = self.product(f)
        changes = {
            'source': lambda m: m.update(source_sha256='0'*64),
            'unit': lambda m: m.update(unit='synthetic::elsewhere/repo'),
            'fixedU': lambda m: m['U_R_indices'].pop(),
            'fixedTP': lambda m: m['U_TP_indices'].append(f.users[-1]),
            'natural': lambda m: m.update(natural_missing_indices=[]),
            'union': lambda m: m['combined_missing_indices'].pop(),
            'partialslot': lambda m: m['masked_AUTHORS_edge_indices'].pop(),
            'extraedge': lambda m: m['masked_AUTHORS_edge_indices'].append(99999),
            'newnatural': lambda m: m.update(newly_masked_indices=m['natural_missing_indices']),
            'gate': lambda m: m.update(original_exact_input_gate='REVIEW_MULTI'),
            'count': lambda m: m['counts'].update(newly_masked=True),
            'intbool': lambda m: m['U_R_indices'].__setitem__(0, True),
            'digest': lambda m: m['selection_groups']['ISSUE']['selected_sha256'].__setitem__(0, '0'*64),
            'extra': lambda m: m.update(private_holdout={'entries': []}),
            'flag': lambda m: m.update(method_execution_enabled=True),
            'seed': lambda m: m.update(seed='other'),
        }
        for name, mutate in changes.items():
            mask = copy.deepcopy(product['mask']); mutate(mask)
            for module in (masked_production, masked_raw):
                with self.subTest(change=name, adapter=module.__name__), self.assertRaises(ValueError):
                    module.compile_masked(blob, manifest, mask)

    def test_reject_original_slice_drift_and_multi_selection(self):
        f = Fixture(); u, v, _ = f.users
        for _ in range(20): f.object('ISSUE', (u,))
        multi = f.object('ISSUE', (u, v))
        blob, manifest, product = self.product(f)
        for key in ('U_R_indices', 'account_node_indices_before_masking', 'primary_node_indices', 'role_edge_indices'):
            bad = copy.deepcopy(manifest); bad[key].pop()
            for module in (masked_production, masked_raw):
                with self.subTest(key=key, adapter=module.__name__), self.assertRaises(ValueError):
                    module.compile_masked(blob, bad, product['mask'])
        bad = copy.deepcopy(product['mask']); bad['newly_masked_indices'] = [multi]
        for module in (masked_production, masked_raw):
            with self.assertRaises(ValueError): module.compile_masked(blob, manifest, bad)
            with self.assertRaises(ValueError): module.compile_masked(blob+b'trailing', manifest, product['mask'])

    def test_private_holdout_never_accepted_or_scientific_functions_called_during_compile(self):
        f = Fixture(); u = f.users[0]
        for _ in range(20): f.object('ISSUE', (u,))
        blob, manifest, product = self.product(f)
        patches = [mock.patch.object(independent_raw.RawSlice, 'evaluate', side_effect=AssertionError('no evaluation')),
                   mock.patch.object(independent_raw, 'scores', side_effect=AssertionError('no scores')),
                   mock.patch.object(independent_raw, 'enumerate_oracle', side_effect=AssertionError('no oracle')),
                   mock.patch.object(minimal_methods, 'audit_simple', side_effect=AssertionError('no bounds')),
                   mock.patch.object(minimal_methods.CompiledSlice, 'evaluate', side_effect=AssertionError('no evaluation')),
                   mock.patch.object(mask_generator, 'generate', side_effect=AssertionError('no selection'))]
        from contextlib import ExitStack
        with ExitStack() as stack:
            for patch in patches: stack.enter_context(patch)
            prod, raw = self.compile(blob, manifest, product)
            self.assertEqual(prod.missing, raw.missing)
            for module in (masked_production, masked_raw):
                for forbidden in (product, product['private_holdout']):
                    with self.assertRaises(ValueError): module.compile_masked(blob, manifest, forbidden)
                with self.assertRaises(TypeError):
                    module.compile_masked(blob, manifest, product['mask'], private_holdout=product['private_holdout'])
                forbidden_slice = dict(manifest, private_holdout=product['private_holdout'])
                with self.assertRaises(ValueError): module.compile_masked(blob, forbidden_slice, product['mask'])

    def test_reject_original_admission_type_drift_and_source_trailing_stream(self):
        f = Fixture(); u = f.users[0]
        for _ in range(20): f.object('ISSUE', (u,))
        blob, manifest, product = self.product(f)
        for module in (masked_production, masked_raw):
            bad = copy.deepcopy(manifest); bad['eligibility']['known_multi_author_objects'] = 1
            with self.assertRaises(ValueError): module.compile_masked(blob, bad, product['mask'])
            bad = copy.deepcopy(manifest); bad['eligibility']['natural_authorless_slots'] = False
            with self.assertRaises(ValueError): module.compile_masked(blob, bad, product['mask'])
            bad = copy.deepcopy(manifest); bad['U_R_indices'][0] = True
            with self.assertRaises(ValueError): module.compile_masked(blob, bad, product['mask'])
            trailing = blob + zlib.compress(b'extra')
            bad = copy.deepcopy(manifest); mask = copy.deepcopy(product['mask'])
            bad['source_sha256'] = mask['source_sha256'] = hashlib.sha256(trailing).hexdigest()
            with self.assertRaises(ValueError): module.compile_masked(trailing, bad, mask)

    def test_input_nonmutation_output_isolation_and_checkpoint_cancellation(self):
        f = Fixture(); u = f.users[0]
        for _ in range(20): f.object('ISSUE', (u,))
        blob, manifest, product = self.product(f)
        before = copy.deepcopy((manifest, product))
        prod, raw = self.compile(blob, manifest, product)
        raw.authors.clear(); prod.known.clear(); prod.addresses[0].append('local-only')
        self.assertEqual((manifest, product), before)
        fresh_prod, fresh_raw = self.compile(blob, manifest, product)
        self.assertTrue(fresh_prod.known)
        self.assertTrue(fresh_raw.authors)
        self.assertNotIn('local-only', fresh_raw.address[0])
        class Cancelled(Exception): pass
        def cancel(): raise Cancelled()
        for module in (masked_production, masked_raw):
            with self.assertRaises(Cancelled): module.compile_masked(blob, manifest, product['mask'], cancel)
        self.assertEqual((manifest, product), before)

    def test_complete_assignment_domain_rejection(self):
        f = Fixture(); u = f.users[0]
        for _ in range(20): f.object('ISSUE', (u,))
        blob, manifest, product = self.product(f)
        for target in self.compile(blob, manifest, product):
            for assignment in ({}, {target.missing[0]: -1, 0: -1}, {target.missing[0]: True}, {target.missing[0]: 99999}):
                with self.assertRaises(ValueError): target.evaluate('R', assignment)
            with self.assertRaises(ValueError): target.identity('not-a-model')


if __name__ == '__main__':
    unittest.main()
