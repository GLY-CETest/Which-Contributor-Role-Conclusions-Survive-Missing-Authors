"""Independent public-mask raw adapter, with no production/preflight imports.

Reconstruct original ownership/U using the frozen independent raw reader.  Hide
whole author slots in both edge replay and author comparisons, discard raw graph
storage, and only then return the scientific view.  Rank selection is the pinned
Gate A responsibility; this module checks mask application, not ranking.
"""
from collections import Counter
import hashlib
import json
import re
import zlib

import independent_raw


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def _encoding(value):
    return json.JSONEncoder(sort_keys=True, ensure_ascii=False, allow_nan=False,
                            separators=(',', ':')).encode(value).encode('utf-8')


def _digest(value):
    return hashlib.sha256(_encoding(value)).hexdigest()


def _ordered_ints(value):
    _check(type(value) is list and all(type(i) is int and i >= 0 for i in value), 'Noninteger index list')
    _check(all(a < b for a, b in zip(value, value[1:])), 'Duplicate or unsorted index list')
    return tuple(value)


class MaskedRawSlice(independent_raw.RawSlice):
    def identity(self, model):
        """Input identity only, not a cross-version implementation cache key."""
        data = self._public_identity.copy()
        data.update(model=model, population_indices_sha256=_digest(sorted(self.population(model))))
        data['input_identity_sha256'] = _digest(data)
        return data


def compile_masked(source_bytes, slice_manifest, mask_manifest, checkpoint=lambda: None):
    checkpoint()
    allowed = set('schema unit source_sha256 commit scheme seed serialization original_exact_input_gate '
        'U_R_indices U_TP_indices natural_missing_indices newly_masked_indices combined_missing_indices '
        'masked_AUTHORS_edge_indices selected_pairs selection_groups counts fixed_population_before_masking '
        'non_AUTHORS_edges_unchanged method_execution_enabled'.split())
    _check(type(mask_manifest) is dict and mask_manifest.keys() == allowed,
           'Only the public mask schema is accepted; no private holdout/product')
    mask = mask_manifest
    _check(type(source_bytes) is bytes and len(source_bytes) <= 8*1024**2, 'Immutable compressed source limit')
    _check(hashlib.sha256(source_bytes).hexdigest() == slice_manifest['source_sha256'] == mask['source_sha256'],
           'Independent source identity mismatch')
    _check(mask['unit'] == slice_manifest['unit'], 'Independent mask unit mismatch')
    _check(not set(slice_manifest).intersection({'private_holdout', 'entries', 'completion_representative', 'author_index'}),
           'Private holdout is not an original slice manifest')
    _check(mask['schema'] == 'ebce-C-mask-manifest-v1.2' and
           mask['serialization'] == 'canonical-json-array-v1.2', 'Independent public schema mismatch')
    _check(type(mask['commit']) is str and re.fullmatch(r'[0-9a-f]{40}', mask['commit']) is not None,
           'Independent commit mismatch')
    _check(mask['scheme'] in {'C-object', 'C-pair'} and
           mask['seed'] in {'EBCE-expansion-v1-1', 'EBCE-expansion-v1-2', 'EBCE-expansion-v1-3'},
           'Independent scenario mismatch')
    _check(mask['fixed_population_before_masking'] is True and mask['non_AUTHORS_edges_unchanged'] is True
           and mask['method_execution_enabled'] is False, 'Independent mask flags mismatch')
    dec = zlib.decompressobj()
    decoded = dec.decompress(source_bytes, 64*1024**2+1)
    _check(len(decoded) <= 64*1024**2 and dec.eof and not dec.unconsumed_tail and not dec.unused_data,
           'Independent inflated/trailing source limit')
    parsed = json.loads(decoded)
    _check(type(parsed) is list and len(parsed) == 2, 'Malformed original wrapper')
    graph = parsed[1]['graphJSON'][1]
    addresses = graph['sortedNodeAddresses']
    _check(all(type(a) is list and len(a) >= 3 and all(type(s) is str for s in a) for a in addresses),
           'Malformed native address')
    for a in addresses:
        if a[:2] == ['sourcecred', 'github']:
            _check(a[2] != 'REPO' or len(a) == 5, 'Noncanonical repository address')
            _check(a[2] != 'COMMENT' or len(a) >= 6, 'Truncated comment address')
            _check(a[2] not in {'ISSUE', 'PULL', 'REVIEW'} or len(a) >= 5, 'Truncated activity address')
    _check(all(type(n['index']) is int and 0 <= n['index'] < len(addresses) for n in graph['nodes']),
           'Malformed original node index')
    for edge in graph['edges']:
        checkpoint()
        _check(all(type(edge[k]) is int and 0 <= edge[k] < len(addresses) for k in ('srcIndex', 'dstIndex'))
               and type(edge['address']) is list and len(edge['address']) >= 3, 'Malformed original edge')
    for field in ('primary_node_indices', 'U_R_indices', 'U_TP_indices',
                  'account_node_indices_before_masking', 'role_edge_indices', 'nonrole_boundary_edge_indices'):
        _ordered_ints(slice_manifest[field])
    checkpoint()
    raw = MaskedRawSlice(source_bytes, slice_manifest)
    # Admission remains the ORIGINAL gate, never recomputed from masked authors.
    admission = slice_manifest['eligibility']
    _check(admission['unit'] == slice_manifest['unit'], 'Independent admission unit drift')
    object_types = ('COMMENT', 'COMMIT', 'ISSUE', 'PULL', 'REVIEW')
    multi = sum(len(a) > 1 for a in raw.authors.values())
    many_parents = sum(len(p) > 1 for p in raw.parent.values())
    _check(many_parents == 0, 'Frozen C single-parent premise changed')
    core = set(raw.kind)
    boundary = []
    surviving_with_indices = []
    all_author_edges = []
    for index, edge in enumerate(raw.raw['edges']):
        checkpoint()
        s, t, rel = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
        if s not in core and t not in core:
            continue
        if rel not in {'AUTHORS', 'REACTS', 'HAS_PARENT', 'MERGED_AS'}:
            if not (s in core and t in core) and all(raw.address[i][:3] != ['sourcecred', 'github', 'USERLIKE'] for i in (s, t)):
                boundary.append(index)
            continue
        if rel == 'AUTHORS':
            _check(t in raw.objects and s in raw.accounts, 'Invalid original author edge')
            all_author_edges.append((index, t))
        if rel == 'REACTS':
            _check(t in raw.objects and raw.kind[t] in {'COMMENT', 'ISSUE', 'PULL', 'REVIEW'},
                   'Invalid original reaction type')
        surviving_with_indices.append((index, (s, t, rel)))
    _check(boundary == slice_manifest['nonrole_boundary_edge_indices'] and
           slice_manifest['qualifying_dependency_closure_complete'] is True, 'Original closure/boundary drift')
    natural = tuple(raw.missing)
    counters = {'eligible_objects': len(raw.objects), 'natural_authorless_slots': len(natural),
        'object_counts_by_type': dict((t, sum(raw.kind[o] == t for o in raw.objects)) for t in object_types),
        'authorless_by_type': dict((t, sum(raw.kind[o] == t for o in natural)) for t in object_types),
        'counted_R_accounts': len(raw.accounts), 'counted_TP_USER_accounts': len(raw.humans),
        'fixed_BOT_nodes': len(raw.accounts-raw.humans), 'known_multi_author_objects': multi,
        'multiple_qualifying_parents': many_parents, 'invalid_role_edges': 0, 'cross_repo_role_dependencies': 0,
        'nonrole_boundary_edges': len(boundary), 'instance_unmapped_eligible_objects': 0,
        'zero_natural_missing': not natural, 'no_eligible_objects': not raw.objects,
        'empty_repo_slice': not raw.objects and not raw.accounts}
    _check(all(_encoding(admission[k]) == _encoding(v) for k, v in counters.items()), 'Original admission data drift')
    gate = admission['exact_input_gate']
    _check((gate == 'INPUT_PRECONDITIONS_PASS') == (multi == 0) and mask['original_exact_input_gate'] == gate,
           'Original input gate drift/upgraded')
    _check(_ordered_ints(mask['U_R_indices']) == tuple(sorted(raw.accounts)) and
           _ordered_ints(mask['U_TP_indices']) == tuple(sorted(raw.humans)), 'Original fixed model domain drift')
    _check(_ordered_ints(mask['natural_missing_indices']) == natural, 'Original natural missing drift')
    new = _ordered_ints(mask['newly_masked_indices'])
    hidden = frozenset(new)
    _check(all(o in raw.authors and len(raw.authors[o]) == 1 for o in hidden), 'Masked non-single original slot')
    combined = tuple(sorted(set(natural).union(hidden)))
    _check(_ordered_ints(mask['combined_missing_indices']) == combined, 'Combined missing drift')
    removed = _ordered_ints(mask['masked_AUTHORS_edge_indices'])
    _check(removed == tuple(i for i, target in all_author_edges if target in hidden), 'Partial/extra hidden AUTHORS edges')
    pairs = mask['selected_pairs']
    _check(type(pairs) is list and all(type(p) is list and len(p) == 2 and all(type(i) is int for i in p) for p in pairs),
           'Malformed selected pairs')
    _check(len(set(map(tuple, pairs))) == len(pairs), 'Repeated pair identity')
    groups = mask['selection_groups']
    _check(type(groups) is dict, 'Malformed mask groups')
    singles = [o for o, authors in raw.authors.items() if len(authors) == 1]
    repo_nodes = [o for o in core if raw.kind[o] == 'REPO']
    _check(len(repo_nodes) == 1, 'Nonunique native repository')
    selected_lists = []
    if mask['scheme'] == 'C-object':
        _check(not pairs and groups.keys() == set(object_types), 'Wrong object group schema')
        for typ in object_types:
            g = groups[typ]
            _check(type(g) is dict and set(g) == {'candidate_count', 'selected_count', 'selected_objects', 'selected_sha256'},
                   'Unexpected object group fields')
            selected = g['selected_objects']
            _check(type(selected) is list and all(type(o) is int for o in selected) and len(set(selected)) == len(selected),
                   'Bad selected object list')
            _check(set(selected) == {o for o in new if raw.kind[o] == typ}, 'Object group/mask disagreement')
            selected_lists.append((g, selected, sum(raw.kind[o] == typ for o in singles), False))
    else:
        _check(groups.keys() == {'PAIR'}, 'Wrong pair group schema')
        candidates = set()
        for c in singles:
            if raw.kind[c] == 'COMMENT':
                candidates.update((c, p) for p in raw.parent[c] if p in singles)
        _check(set(map(tuple, pairs)) <= candidates and {o for pair in pairs for o in pair} == hidden,
               'Pair original qualification/union drift')
        g = groups['PAIR']
        _check(type(g) is dict and set(g) == {'candidate_count', 'selected_count', 'selected_pairs', 'selected_sha256'}
               and g['selected_pairs'] == pairs, 'Unexpected pair group fields')
        selected_lists.append((g, pairs, len(candidates), True))
    for group, selected, count, is_pair in selected_lists:
        _check(type(group['candidate_count']) is int and group['candidate_count'] == count and
               type(group['selected_count']) is int and group['selected_count'] == count//20 == len(selected),
               'Independent selected floor/count drift')
        digest_list = []
        for selected_id in selected:
            native = [raw.address[i] for i in selected_id] if is_pair else raw.address[selected_id]
            serialized = json.JSONEncoder(ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode(
                [mask['seed'], mask['commit'], raw.address[repo_nodes[0]], native]).encode('utf-8')
            digest_list.append(hashlib.sha256(serialized).hexdigest())
        _check(group['selected_sha256'] == digest_list, 'Independent selected digest drift')
    by_type = Counter(raw.kind[o] for o in new)
    counts = dict(natural_missing=len(natural), newly_masked=len(new), combined_missing=len(combined),
        new_by_type={t: by_type[t] for t in object_types}, selected_pairs=len(pairs),
        pair_endpoint_occurrences=2*len(pairs),
        pair_endpoint_duplicates_removed=2*len(pairs)-len(new) if mask['scheme'] == 'C-pair' else 0,
        masked_AUTHORS_edges=len(removed))
    _check(_encoding(mask['counts']) == _encoding(counts), 'Independent mask count/schema drift')
    removed_set = frozenset(removed)
    raw.edges = tuple(edge for i, edge in surviving_with_indices if i not in removed_set)
    raw.authors = {o: set() if o in hidden else set(authors) for o, authors in raw.authors.items()}
    raw.missing = combined
    raw.original_exact_input_gate = gate
    raw.natural_missing, raw.newly_masked = natural, new
    raw.original_role_edge_indices = tuple(slice_manifest['role_edge_indices'])
    raw.masked_AUTHORS_edge_indices = removed
    raw.surviving_role_edge_indices = tuple(i for i, _ in surviving_with_indices if i not in removed_set)
    raw._public_identity = dict(schema='ebce-masked-view-v1', unit=mask['unit'], source_sha256=mask['source_sha256'],
        slice_manifest_canonical_sha256=_digest(slice_manifest), mask_manifest_canonical_sha256=_digest(mask),
        commit=mask['commit'], scheme=mask['scheme'], seed=mask['seed'], original_exact_input_gate=gate,
        combined_missing_indices_sha256=_digest(list(combined)))
    # RawSlice.evaluate/local checker need neither raw nor node descriptions.
    # Discard them, rather than leak original authors through an auxiliary field.
    del raw.raw
    del raw.nodes
    checkpoint()
    return raw
