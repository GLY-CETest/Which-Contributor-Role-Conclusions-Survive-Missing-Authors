"""Gate B public-mask application; no mask selection, IO, scoring or caching.

Original ownership/populations are validated before hiding author slots.  Only
the public Gate A mask is accepted, never its private holdout/product wrapper.
The caller must pin the independently approved Gate A mask bytes: this adapter
validates application and selected-identity consistency, not rank selection.
"""
from collections import defaultdict
import hashlib
import json
import re

import minimal_methods
import preflight

KINDS = ('COMMENT', 'COMMIT', 'ISSUE', 'PULL', 'REVIEW')
FIELDS = {'schema', 'unit', 'source_sha256', 'commit', 'scheme', 'seed',
          'serialization', 'original_exact_input_gate', 'U_R_indices', 'U_TP_indices',
          'natural_missing_indices', 'newly_masked_indices', 'combined_missing_indices',
          'masked_AUTHORS_edge_indices', 'selected_pairs', 'selection_groups', 'counts',
          'fixed_population_before_masking', 'non_AUTHORS_edges_unchanged',
          'method_execution_enabled'}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _sha(value):
    return hashlib.sha256(_json(value)).hexdigest()


def _indices(value, label):
    require(type(value) is list and all(type(v) is int and v >= 0 for v in value),
            'Bad indices: ' + label)
    require(value == sorted(set(value)), 'Unsorted or repeated indices: ' + label)
    return set(value)


class MaskedCompiledSlice(minimal_methods.CompiledSlice):
    """Frozen methods inherited unchanged; no original hidden-author map stored."""
    def identity(self, model):
        """Input identity only; any future cache must also bind the code freeze."""
        population = self.population(model)
        result = dict(self._public_identity, model=model,
                      population_indices_sha256=_sha(sorted(population)))
        result['input_identity_sha256'] = _sha(result)
        return result


def compile_masked(source_bytes, slice_manifest, mask_manifest, checkpoint=lambda: None):
    checkpoint()
    require(type(source_bytes) is bytes, 'Original source must be immutable bytes')
    require(type(mask_manifest) is dict and set(mask_manifest) == FIELDS,
            'Require public mask only; unexpected/missing fields or private holdout')
    m = mask_manifest
    require(m['schema'] == 'ebce-C-mask-manifest-v1.2', 'Mask schema')
    require(m['serialization'] == 'canonical-json-array-v1.2', 'Mask serialization')
    require(m['scheme'] in ('C-object', 'C-pair') and
            m['seed'] in ('EBCE-expansion-v1-1', 'EBCE-expansion-v1-2', 'EBCE-expansion-v1-3'),
            'Unprespecified mask scenario')
    require(type(m['commit']) is str and re.fullmatch('[0-9a-f]{40}', m['commit']), 'Mask commit')
    require(m['fixed_population_before_masking'] is True and
            m['non_AUTHORS_edges_unchanged'] is True and m['method_execution_enabled'] is False,
            'Mask application flags')
    require(hashlib.sha256(source_bytes).hexdigest() == slice_manifest['source_sha256'] ==
            m['source_sha256'], 'Mask/source identity drift')
    require(m['unit'] == slice_manifest['unit'] == slice_manifest['eligibility']['unit'],
            'Mask/slice unit drift')
    require(not ({'private_holdout', 'entries', 'completion_representative', 'author_index'} & set(slice_manifest)),
            'Private holdout is not a slice input')
    for field in ('primary_node_indices', 'U_R_indices', 'U_TP_indices',
                  'account_node_indices_before_masking', 'role_edge_indices', 'nonrole_boundary_edge_indices'):
        _indices(slice_manifest[field], 'original ' + field)
    plain = preflight.decompress_bounded(source_bytes, 8*1024**2, 64*1024**2)
    graph, address, nodes, repos, owners, unmapped = preflight.parse_and_own(plain)
    checkpoint()
    repo_key = slice_manifest['unit'].split('::', 1)[1].casefold()
    require(repo_key in repos, 'Slice repository absent')
    report, objects = preflight.check_slice(
        graph, address, nodes, owners, repo_key, slice_manifest, slice_manifest['eligibility'],
        slice_manifest['protocol_sha256'],
        {'path': slice_manifest['source_file'], 'sha256': slice_manifest['source_sha256']}, unmapped)
    require(all(_json(value) == _json(report[field]) for field, value in slice_manifest['eligibility'].items()
                if field in report), 'Original admission scalar/type drift')
    require(report['invalid_role_edges'] == report['cross_repo_role_dependencies'] ==
            report['instance_unmapped_eligible_objects'] == 0, 'Invalid original data gate')
    require(report['multiple_qualifying_parents'] == 0, 'Frozen C parent premise changed')
    gate = slice_manifest['eligibility']['exact_input_gate']
    require(m['original_exact_input_gate'] == gate, 'Original input gate changed')
    accounts = frozenset(slice_manifest['U_R_indices'])
    humans = frozenset(slice_manifest['U_TP_indices'])
    for field, expected in (('U_R_indices', accounts), ('U_TP_indices', humans)):
        require(_indices(m[field], field) == expected, 'Fixed original population drift')
    original = {o: set() for o in objects}
    parents = defaultdict(set)
    author_indices = defaultdict(list)
    for index in slice_manifest['role_edge_indices']:
        checkpoint()
        e = graph['edges'][index]
        s, t, rel = e['srcIndex'], e['dstIndex'], e['address'][2]
        if rel == 'AUTHORS':
            original[t].add(s)
            author_indices[t].append(index)
        elif rel == 'HAS_PARENT' and address[s][2] == 'COMMENT' and address[t][2] in ('ISSUE', 'PULL', 'REVIEW'):
            parents[s].add(t)
    natural = {o for o in objects if not original[o]}
    singles = {o for o in objects if len(original[o]) == 1}
    hidden = _indices(m['newly_masked_indices'], 'newly masked')
    require(hidden <= singles, 'Only original known-single slots may be hidden')
    require(_indices(m['natural_missing_indices'], 'natural missing') == natural,
            'Original natural missing changed')
    require(_indices(m['combined_missing_indices'], 'combined missing') == natural | hidden,
            'Combined missing is not original natural union new mask')
    removed = _indices(m['masked_AUTHORS_edge_indices'], 'masked AUTHORS')
    require(removed == {i for o in hidden for i in author_indices[o]},
            'Mask must hide every and only AUTHORS representation of each selected slot')
    pairs = m['selected_pairs']
    require(type(pairs) is list and all(type(p) is list and len(p) == 2 and
            all(type(o) is int for o in p) for p in pairs), 'Malformed selected pair')
    require(len({tuple(p) for p in pairs}) == len(pairs), 'Repeated selected pair')
    groups = m['selection_groups']
    require(type(groups) is dict, 'Malformed selection groups')
    def selected_group(group, choices, selected, pair=False):
        keys = {'candidate_count', 'selected_count', 'selected_sha256',
                'selected_pairs' if pair else 'selected_objects'}
        require(type(group) is dict and set(group) == keys, 'Unexpected selection group fields')
        require(type(group['candidate_count']) is int and group['candidate_count'] == len(choices),
                'Candidate count drift')
        require(type(group['selected_count']) is int and
                group['selected_count'] == len(selected) == len(choices)//20, 'Selection floor/count drift')
        require(group['selected_pairs' if pair else 'selected_objects'] == selected,
                'Selected group identity drift')
        digests = []
        for item in selected:
            ident = [address[item[0]], address[item[1]]] if pair else address[item]
            payload = [m['seed'], m['commit'], address[repos[repo_key]], ident]
            digests.append(hashlib.sha256(json.dumps(payload, ensure_ascii=False,
                           separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest())
        require(group['selected_sha256'] == digests, 'Selected identity digest drift')
    if m['scheme'] == 'C-object':
        require(pairs == [] and set(groups) == set(KINDS), 'Object selection schema')
        for kind in KINDS:
            group = groups[kind]
            selected = group.get('selected_objects') if type(group) is dict else None
            require(type(selected) is list and all(type(o) is int for o in selected) and
                    len(set(selected)) == len(selected) and set(selected) ==
                    {o for o in hidden if address[o][2] == kind}, 'Selected object partition')
            selected_group(group, [o for o in singles if address[o][2] == kind], selected)
    else:
        require(set(groups) == {'PAIR'}, 'Pair selection schema')
        candidates = {(c, p) for c in singles if address[c][2] == 'COMMENT'
                      for p in parents.get(c, ()) if p in singles}
        require(all(tuple(p) in candidates for p in pairs), 'Invalid original known-single pair')
        require({o for p in pairs for o in p} == hidden, 'Pair endpoint mask drift')
        selected_group(groups['PAIR'], candidates, pairs, True)
    counts = {'natural_missing': len(natural), 'newly_masked': len(hidden),
              'combined_missing': len(natural | hidden),
              'new_by_type': {kind: sum(address[o][2] == kind for o in hidden) for kind in KINDS},
              'selected_pairs': len(pairs), 'pair_endpoint_occurrences': 2*len(pairs),
              'pair_endpoint_duplicates_removed': 2*len(pairs)-len(hidden) if m['scheme'] == 'C-pair' else 0,
              'masked_AUTHORS_edges': len(removed)}
    require(_json(m['counts']) == _json(counts), 'Mask count/schema drift')
    # Build only sanitized scientific state.  Original author sets remain local.
    result = MaskedCompiledSlice.__new__(MaskedCompiledSlice)
    result.addresses = address
    result.primary = frozenset(slice_manifest['primary_node_indices'])
    result.accounts, result.humans = accounts, humans
    result.kinds = {o: address[o][2] for o in objects}
    result.known = {o: frozenset() if o in hidden else frozenset(a) for o, a in original.items()}
    result.parents = {o: frozenset(p) for o, p in parents.items()}
    reacts = defaultdict(set)
    merged = set()
    for index in slice_manifest['role_edge_indices']:
        checkpoint()
        e = graph['edges'][index]
        if e['address'][2] == 'REACTS':
            reacts[e['srcIndex']].add(e['dstIndex'])
        elif e['address'][2] == 'MERGED_AS':
            merged.add(e['dstIndex'])
    result.reacts = {u: frozenset(targets) for u, targets in reacts.items()}
    result.merged = merged
    result.missing = tuple(sorted(natural | hidden))
    result.missing_set = frozenset(result.missing)
    result.original_exact_input_gate = gate
    result.natural_missing = tuple(sorted(natural))
    result.newly_masked = tuple(sorted(hidden))
    result.original_role_edge_indices = tuple(slice_manifest['role_edge_indices'])
    result.masked_AUTHORS_edge_indices = tuple(sorted(removed))
    result.surviving_role_edge_indices = tuple(i for i in result.original_role_edge_indices if i not in removed)
    result._public_identity = {'schema': 'ebce-masked-view-v1', 'unit': m['unit'],
        'source_sha256': m['source_sha256'], 'slice_manifest_canonical_sha256': _sha(slice_manifest),
        'mask_manifest_canonical_sha256': _sha(m), 'commit': m['commit'], 'scheme': m['scheme'],
        'seed': m['seed'], 'original_exact_input_gate': gate,
        'combined_missing_indices_sha256': _sha(list(result.missing))}
    checkpoint()
    return result
