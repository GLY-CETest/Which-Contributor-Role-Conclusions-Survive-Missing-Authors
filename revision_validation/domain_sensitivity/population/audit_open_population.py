#!/usr/bin/env python3
"""Verify pinned graphs and replay one explicit open-population extension.

This is a mathematical sensitivity construction, not a reconstruction of
historical authors or a missingness-mechanism classification. Each missing,
unmerged Commit receives its own fresh USER account in its project; every
other missing object remains external. No existing account/edge is removed.
The retained independent evaluator is used unchanged.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True


ROLE = {'developer': 'DEV', 'reporter': 'REP', 'merger': 'MER',
        'reviewer': 'REV', 'commenter': 'COM', 'cheerleader': 'CHE'}


class Utf8Input:
    """Make the retained evaluator's Path.read_text portable on Windows."""
    def __init__(self, path):
        self.path = path

    def read_text(self):
        return self.path.read_text(encoding='utf-8')


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n',
                    encoding='utf-8')


def hist(roles):
    return Counter('-'.join(sorted(ROLE[r] for r in rs)) or 'NONE'
                   for rs in roles.values())


def ranking(counts):
    counts = {key: value for key, value in counts.items() if key != 'NONE'}
    return [{'configuration': key, 'count': value,
             'rank': 1 + sum(v > value for v in counts.values())}
            for key, value in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ]


def run(args):
    root, graphs, out = (Path(p).resolve() for p in
                         (args.package_root, args.graphs, args.out))
    out.mkdir(parents=True)
    evaluator = root / 'science/code/object_evaluator.py'
    spec = importlib.util.spec_from_file_location('independent_object_evaluator', evaluator)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pins_path = root / 'EXPECTED_SCIENTIFIC_INPUTS.json'
    pins = json.loads(pins_path.read_text(encoding='utf-8'))['files']
    inputs = [(rel, pin) for rel, pin in sorted(pins.items())
              if rel.startswith('science/inputs/graphs/')]
    assert len(inputs) == 100
    rows, certificates = [], []
    model_rows = {model: [] for model in 'RTP'}
    model_histograms = {model: {'anchor': Counter(), 'extended': Counter()} for model in 'RTP'}
    totals_anchor, totals_extended = Counter(), Counter()
    keys = {'graph': Counter(), 'node': Counter(), 'edge': Counter()}
    missing_types, merged_missing = Counter(), 0
    all_missing_addresses = set()
    for rel, pin in inputs:
        path = graphs / Path(rel).name
        blob = path.read_bytes()
        assert len(blob) == pin['bytes']
        assert hashlib.sha256(blob).hexdigest() == pin['sha256']
        del blob
        g = module.Graph(Utf8Input(path))
        for key in g.raw:
            keys['graph'][key] += 1
        for node in g.raw['nodes']:
            keys['node'].update(node.keys())
        for edge in g.raw['edges']:
            keys['edge'].update(edge.keys())
        for obj in g.missing:
            address = tuple(g.addr[obj])
            assert address not in all_missing_addresses, 'Missing object shared across graphs'
            all_missing_addresses.add(address)
            missing_types[g.kind[obj]] += 1
            merged_missing += int(g.kind[obj] == 'COMMIT' and obj in g.merged)
        a0 = {obj: -1 for obj in g.missing}
        anchors = {model: g.eval(model, a0) for model in 'RTP'}
        anchor = anchors['R']
        chosen = sorted(obj for obj in g.missing
                        if g.kind[obj] == 'COMMIT' and obj not in g.merged)
        # Fresh IDs lie above every address index, so they cannot alias a raw node.
        start = len(g.addr)
        assignments = dict(a0)
        fresh_ids = set()
        object_records = []
        for offset, obj in enumerate(chosen):
            fresh = start + offset
            assert fresh not in g.present
            g.present.add(fresh)
            g.kind[fresh] = 'USER'
            fresh_ids.add(fresh)
            assignments[obj] = fresh
            object_records.append({'object_index': obj, 'object_address': g.addr[obj],
                                   'fresh_account_index': fresh})
        extended_profiles = {model: g.eval(model, assignments) for model in 'RTP'}
        extended = extended_profiles['R']
        assert all(extended[u] == rs for u, rs in anchor.items())
        assert all(extended[u] == {'developer'} for u in fresh_ids)
        st0, st1 = g.stats(anchor), g.stats(extended)
        assert st1['S'] == st0['S'] + len(chosen)
        assert st1['M'] == st0['M']
        assert st1['D'] == st0['D'] + len(chosen)
        totals_anchor.update(hist(anchor))
        totals_extended.update(hist(extended))
        name = path.name
        repo = '/'.join(name.split('__')[1:3])
        for model in 'RTP':
            model_anchor, model_extended = anchors[model], extended_profiles[model]
            assert all(model_extended[u] == rs for u, rs in model_anchor.items())
            assert all(model_extended[u] == {'developer'} for u in fresh_ids)
            a_stats, e_stats = g.stats(model_anchor), g.stats(model_extended)
            assert e_stats['S'] == a_stats['S'] + len(chosen)
            assert e_stats['M'] == a_stats['M']
            assert e_stats['D'] == a_stats['D'] + len(chosen)
            model_histograms[model]['anchor'].update(hist(model_anchor))
            model_histograms[model]['extended'].update(hist(model_extended))
            model_rows[model].append({
                'graph': name, 'repo': repo, 'model': model,
                'missing_objects': len(g.missing), 'fresh_accounts': len(chosen),
                'anchor': a_stats, 'extended': e_stats,
                'open_domain_coarse_D_lower': a_stats['D'] - 2 * len(g.missing),
                'open_domain_coarse_D_upper': a_stats['D'] + 2 * len(g.missing),
                'old_account_roles_unchanged': True,
            })
        rows.append({'graph': name, 'repo': repo, 'sha256': pin['sha256'],
                     'missing_objects': len(g.missing),
                     'open_domain_coarse_D_lower': st0['D'] - 2 * len(g.missing),
                     'open_domain_coarse_D_upper': st0['D'] + 2 * len(g.missing),
                     'fresh_accounts': len(chosen), 'anchor': st0, 'extended': st1,
                     'anchor_majority': st0['D'] > 0,
                     'extended_majority': st1['D'] > 0,
                     'old_account_roles_unchanged': True})
        certificates.append({'graph': name, 'sha256': pin['sha256'],
                             'default_assignment': 'external',
                             'fresh_unmerged_commit_assignments': object_records})
        print(f'{name}: +{len(chosen)} fresh accounts, D {st0["D"]} -> {st1["D"]}', flush=True)
    assert totals_anchor['DEV'] == 800
    assert sum(missing_types.values()) == 3037
    new_majorities = [r['repo'] for r in rows if not r['anchor_majority'] and r['extended_majority']]
    lost_majorities = [r['repo'] for r in rows if r['anchor_majority'] and not r['extended_majority']]
    coarse_positive = [r['repo'] for r in rows if r['open_domain_coarse_D_lower'] > 0]
    coarse_nonpositive = [r['repo'] for r in rows if r['open_domain_coarse_D_upper'] <= 0]
    airtap = next(r for r in rows if r['repo'] == 'airtap/airtap')
    # All missing Airtap objects supply only DEV. The 33 DEV-only accounts
    # remain singletons; only its nine other singletons can become multi-role.
    # A new account receives DEV alone and cannot lower D. This is a lower
    # bound across arbitrary grouping of new authors, not just this witness.
    assert airtap['fresh_accounts'] == airtap['missing_objects'] == 111
    assert airtap['anchor']['histogram']['developer'] == 33
    airtap_lower = airtap['anchor']['D'] - 2 * (
        airtap['anchor']['S'] - airtap['anchor']['histogram']['developer'])
    assert airtap_lower == 8
    guaranteed_positive = sorted(set(coarse_positive) | {'airtap/airtap'})
    retained_path = root / 'observed_run/majority/current/CURRENT_MAJORITY_300.json'
    retained = json.loads(retained_path.read_text(encoding='utf-8'))
    retained_positive = sorted(r['repo'] for r in retained
                               if r['model'] == 'R' and r['current_status'] == 'robust_majority')
    assert guaranteed_positive == retained_positive
    summary = {
        'schema_version': 1,
        'status': 'passed',
        'domain': 'R extended with one distinct, previously uncounted USER per missing unmerged Commit; all other missing objects external',
        'interpretation': 'One attainable completion of the explicitly enlarged domain; not an empirical author reconstruction, probability estimate, rank bound, or evidence of actual new authors.',
        'graphs': len(rows),
        'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'input_manifest_sha256': hashlib.sha256(pins_path.read_bytes()).hexdigest(),
        'evaluator_sha256': hashlib.sha256(evaluator.read_bytes()).hexdigest(),
        'missing_object_types': dict(missing_types),
        'missing_merged_commits': merged_missing,
        'fresh_accounts': sum(r['fresh_accounts'] for r in rows),
        'all_old_account_roles_unchanged': all(r['old_account_roles_unchanged'] for r in rows),
        'anchor_population': sum(r['anchor']['population'] for r in rows),
        'extended_population': sum(r['extended']['population'] for r in rows),
        'anchor_majority_projects': sum(r['anchor_majority'] for r in rows),
        'extended_majority_projects': sum(r['extended_majority'] for r in rows),
        'new_majority_projects': new_majorities,
        'lost_majority_projects': lost_majorities,
        'open_domain_majority_certificates': {
            'domain': 'For each graph add m fresh USER slots, where m is its number of missing objects. They have no other observed edges. Each missing object is assigned once to an old account, one of these slots, or external. Unused slots remain roleless. Old graph relations are fixed. This represents all finite new-author partitions because at most m fresh accounts can receive an object.',
            'reason': 'Extend the anchor with zero-role new accounts. Each changed object has one recipient and each q contribution remains in {-1,0,1}, hence |D-D0| <= 2m. Airtap strengthens its lower bound because every missing object supplies only DEV.',
            'coarse_always_positive': len(coarse_positive),
            'airtap_additional_D_lower': airtap_lower,
            'always_positive_projects': guaranteed_positive,
            'same_70_as_retained_fixed_R_domain': True,
            'coarse_always_nonpositive_projects': coarse_nonpositive,
            'new_positive_witnesses_for_fixed_domain_nonpositive': new_majorities,
            'classification_combining_retained_fixed_domain_countermodels': {
                'always_positive': len(guaranteed_positive),
                'variable': 100 - len(guaranteed_positive) - len(coarse_nonpositive),
                'always_nonpositive': len(coarse_nonpositive)},
            'countermodel_dependency': 'The existing 14 variable fixed-domain queries retain both witnesses because the fixed domain embeds in the open domain. The three new positive witnesses are replayed here; their nonpositive all-external anchors are also replayed here.',
            'retained_current_table_sha256': hashlib.sha256(retained_path.read_bytes()).hexdigest(),
        },
        'anchor_configuration_ranking': ranking(totals_anchor),
        'extended_configuration_ranking': ranking(totals_extended),
        'raw_field_inventory': {group: dict(counts) for group, counts in keys.items()},
        'field_interpretation': 'Graph nodes have descriptions, indices and timestamps; edges encode graph relations. No dedicated author/committer email/header, missingness-cause label, deleted-account flag or historical email-account mapping field appears. Free-text descriptions and addresses are not mechanism annotations.',
    }
    model_summary = {}
    for model in 'RTP':
        mr = model_rows[model]
        cp = sorted(r['repo'] for r in mr if r['open_domain_coarse_D_lower'] > 0)
        cn = sorted(r['repo'] for r in mr if r['open_domain_coarse_D_upper'] <= 0)
        ar = next(r for r in mr if r['repo'] == 'airtap/airtap')
        assert ar['fresh_accounts'] == ar['missing_objects'] == 111
        assert ar['anchor']['histogram']['developer'] == 33
        alower = ar['anchor']['D'] - 2 * (ar['anchor']['S'] - 33)
        assert alower == (8 if model == 'R' else 9)
        gp = sorted(set(cp) | {'airtap/airtap'})
        fixed = {r['repo']: r['current_status'] for r in retained if r['model'] == model}
        assert gp == sorted(repo for repo, status in fixed.items() if status == 'robust_majority')
        assert all(fixed[repo] == 'robust_nonmajority' for repo in cn)
        old_variable = sorted(repo for repo, status in fixed.items() if status == 'both_attained')
        new_variable = [r for r in mr if fixed[r['repo']] == 'robust_nonmajority' and r['repo'] not in cn]
        assert all(r['anchor']['D'] <= 0 and r['extended']['D'] > 0 for r in new_variable)
        assert len(gp) + len(cn) + len(old_variable) + len(new_variable) == 100
        assert len(cp) == 69 and len(gp) == 70 and len(cn) == 13
        model_summary[model] = {
            'anchor_majority_projects': sum(r['anchor']['D'] > 0 for r in mr),
            'witness_majority_projects': sum(r['extended']['D'] > 0 for r in mr),
            'coarse_positive_projects': cp,
            'airtap_additional_D_lower': alower,
            'always_positive_projects': gp,
            'coarse_always_nonpositive_projects': cn,
            'old_variable_projects_embedded': old_variable,
            'new_variable_projects_with_replayed_witnesses': [
                {'repo': r['repo'], 'anchor_D': r['anchor']['D'],
                 'witness_D': r['extended']['D'], 'fresh_accounts': r['fresh_accounts']}
                for r in new_variable],
            'complete_classification': {'always_positive': len(gp),
                                        'variable': len(old_variable) + len(new_variable),
                                        'always_nonpositive': len(cn)},
            'anchor_configuration_ranking': ranking(model_histograms[model]['anchor']),
            'witness_configuration_ranking': ranking(model_histograms[model]['extended']),
        }
    summary['all_models'] = model_summary
    summary['finite_open_domain'] = summary['open_domain_majority_certificates']['domain']
    dump(out / 'SUMMARY.json', summary)
    dump(out / 'PROJECTS.json', rows)
    dump(out / 'ALL_MODEL_PROJECTS.json', model_rows)
    dump(out / 'ASSIGNMENTS.json', certificates)
    print(json.dumps({k: summary[k] for k in ['status', 'missing_object_types',
          'missing_merged_commits', 'fresh_accounts', 'anchor_majority_projects',
          'extended_majority_projects', 'new_majority_projects', 'lost_majority_projects']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root', required=True)
    parser.add_argument('--graphs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if not __debug__ or Path(args.out).exists():
        parser.error('Assertions must be enabled and --out must be new')
    package, output = Path(args.package_root).resolve(), Path(args.out).resolve()
    if output == package or package in output.parents:
        parser.error('--out must be outside the reproduction package')
    run(args)
