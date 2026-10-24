"""Construct the nine-row R summary from supplied JSON bytes, not raw graphs.

Standard-library-only and side-effect free: no I/O, graph evaluators or solver
imports. This checks consistency and provenance of supplied evidence, not the
scientific validity of the underlying evaluations. See RANKING_SUMMARY_SCHEMA.md.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import PurePosixPath

PAIRS = ((32, 2), (2, 16), (16, 48), (48, 34), (34, 1),
         (1, 50), (50, 18), (18, 5), (5, 63))
DEFAULT_LOCATIONS = {
    'legacy_rows': ('package', 'science/reference/baseline/ebce_next_20261010/analysis/top10_order_results.json'),
    'legacy_witnesses': ('package', 'science/reference/baseline/ebce_next_20261010/analysis/top10_order_witnesses.json'),
    'typed': ('run', 'majority/historical/fresh/tables/gain_checks.json'),
    'canonical_result': ('run', 'canonical/runtime/RESULT.json'),
    'canonical_assignment': ('run', 'canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json'),
    'extension': ('run', 'ranking/FRESH_1_50_COMPLETE.json'),
}
ORIGINS = {'current_pipeline_evidence',
           'derived_from_stored_evidence_without_raw_graph_replay'}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _assignments(rows, field, identity):
    """Count stored assignment rows, not role evaluations or raw completeness."""
    _require(len(rows) == 100, 'Expected 100 stored graph rows')
    _require(len({r[identity] for r in rows}) == 100, 'Duplicate graph row')
    assignments = [r[field] for r in rows]
    _require(all(isinstance(a, dict) for a in assignments), 'Assignment must be a mapping')
    _require(sum(map(len, assignments)) == 3037, 'Expected 3037 stored assignments')
    _require(all(type(v) is int and v >= -1 for a in assignments for v in a.values()),
             'Invalid recipient index')
    return sum(v != -1 for a in assignments for v in a.values())


def build_current_summary(evidence_bytes, *, evidence_origin, source_locations=None):
    """Return schema-v2 rows; source roots are package root and run-output root.

    The caller supplies six exact JSON byte strings and truthful evidence_origin.
    Paths are root-relative and SHA256s bind the actual supplied bytes. At runtime
    the existing scientific pipeline is responsible for raw-graph verification.
    This function never asserts that a new numerical run has occurred.
    """
    _require(evidence_origin in ORIGINS, 'Explicit evidence origin required')
    locations = dict(DEFAULT_LOCATIONS if source_locations is None else source_locations)
    _require(set(evidence_bytes) == set(DEFAULT_LOCATIONS), 'Evidence keys differ')
    _require(set(locations) == set(DEFAULT_LOCATIONS), 'Source keys differ')
    for key, (root, path) in locations.items():
        p = PurePosixPath(path)
        _require(root == DEFAULT_LOCATIONS[key][0], 'Incorrect source root')
        _require(path and not p.is_absolute() and '..' not in p.parts and '\\' not in path,
                 'Unsafe source path')
        _require(isinstance(evidence_bytes[key], bytes), 'Evidence must be exact bytes')
    data = {k: json.loads(v) for k, v in evidence_bytes.items()}

    def source(key, selector):
        root, path = locations[key]
        return {'root': root, 'path': path,
                'sha256': sha256(evidence_bytes[key]).hexdigest(), 'selector': selector}

    rows = data['legacy_rows']
    _require(tuple((r['A'], r['B']) for r in rows) == PAIRS,
             'Missing, duplicated or reordered adjacent pair')
    cases = data['legacy_witnesses']
    _require(len(cases) == 9 and {(x['A'], x['B']) for x in cases} == set(PAIRS),
             'Missing or duplicated legacy witness pair')
    cases = {(x['A'], x['B']): x for x in cases}
    typed = data['typed']['COM_minus_REP_upper']['R']
    _require(typed['typed_supply_upper'] == typed['independent_typed_upper'] == -18,
             'Typed bound does not match this release')
    _require(typed['old_upper'] == 89, 'Legacy typed comparator differs')
    canonical = data['canonical_assignment']
    checked = data['canonical_result']
    _require(checked['status'] == 'PASS' and checked['errors'] == 0,
             'Canonical stored result does not report PASS with no errors')
    expected_counts = {'base_role1': 632, 'base_role4': 90, 'base_role8': 14,
                       'base_issue': 18, 'extension_issue': 54}
    _require(canonical['counts'] == checked['counts'] == expected_counts,
             'Canonical construction counts differ')
    canonical_budget = _assignments(canonical['rows'], 'complete_assignment', 'graph')
    _require(canonical_budget == sum(canonical['counts'].values()) == 808,
             'Canonical budget differs from stored assignments')
    hist = canonical['final_histogram']
    _require(hist == checked['stage_totals']['final']['histogram'],
             'Canonical histogram differs from independent stored result')
    _require((hist['48'], hist['34']) == (1164, 1165), 'Canonical counts differ')
    extension = data['extension']
    extension_budget = _assignments(extension['graphs'], 'complete_assignment', 'graph')
    _require((extension['A'], extension['B'], extension['model']) == (1, 50, 'R'),
             'Incorrect extension pair/model')
    _require(extension_budget == extension['new_budget'] == 282,
             'Extension budget differs from stored assignments')
    _require((extension['attained_A'], extension['attained_B'], extension['new_difference'])
             == (622, 623, 1), 'Extension does not attain the stated reversal')
    _require((extension['new_pooled_histogram']['1'], extension['new_pooled_histogram']['50'])
             == (622, 623), 'Extension histogram differs')

    output = []
    for old in rows:
        A, B = old['A'], old['B']
        select = {'A': A, 'B': B}
        legacy_source = source('legacy_rows', {'match': select})
        witness_source = source('legacy_witnesses', {'match': select, 'field': 'witnesses'})
        old_graphs = cases[A, B]['witnesses']
        old_budget = _assignments(old_graphs, 'assignments', 'index')
        _require((sum(g['A'] for g in old_graphs), sum(g['B'] for g in old_graphs), old_budget)
                 == (old['attained_A'], old['attained_B'], old['budget']),
                 'Legacy witness counts/budget differ from historical summary')
        _require(sum(g['bound'] for g in old_graphs) == old['upper_B_minus_A'],
                 'Legacy bound differs from stored graph bounds')
        bound = {'upper_B_minus_A': old['upper_B_minus_A'],
                 'method': 'historical_role_envelope_bound',
                 'sharpness_claimed': False, 'source': deepcopy(legacy_source)}
        witness = {'attained_A': old['attained_A'], 'attained_B': old['attained_B'],
                   'budget': old_budget, 'budget_kind': 'sufficient',
                   'construction': 'historical_complete_assignment',
                   'source': deepcopy(legacy_source),
                   'complete_assignment_source': witness_source}
        if (A, B) == (2, 16):
            bound = {'upper_B_minus_A': typed['typed_supply_upper'],
                     'method': 'typed_object_supply_bound', 'sharpness_claimed': False,
                     'source': source('typed', 'COM_minus_REP_upper.R.typed_supply_upper'),
                     'corroborating_source': source('typed', 'COM_minus_REP_upper.R.independent_typed_upper')}
        elif (A, B) == (48, 34):
            witness = {'attained_A': hist['48'], 'attained_B': hist['34'],
                       'budget': canonical_budget, 'budget_kind': 'sufficient',
                       'construction': 'deterministic_quotas',
                       'source': source('canonical_result', 'stage_totals.final.histogram'),
                       'complete_assignment_source': source('canonical_assignment', 'rows[*].complete_assignment'),
                       'budget_source': source('canonical_assignment', 'count non-external recipients in rows[*].complete_assignment')}
        elif (A, B) == (1, 50):
            witness = {'attained_A': extension['attained_A'], 'attained_B': extension['attained_B'],
                       'budget': extension_budget, 'budget_kind': 'sufficient',
                       'construction': 'fixed_historical_witness_extension',
                       'source': source('extension', ['attained_A', 'attained_B', 'new_budget']),
                       'complete_assignment_source': source('extension', 'graphs[*].complete_assignment')}
        upper = bound['upper_B_minus_A']
        difference = witness['attained_B'] - witness['attained_A']
        _require(difference <= upper, 'Selected witness exceeds supplied upper bound')
        status = ('strict_order_certified' if upper < 0 else
                  'reversal_attained' if difference > 0 else 'unresolved')
        decisive = ('current_bound' if status == 'strict_order_certified' else
                    'current_witness' if status == 'reversal_attained' else None)
        output.append({'schema_version': 2, 'model': 'R', 'A': A, 'B': B,
                       'A0': old['A0'], 'B0': old['B0'],
                       'current_status': status, 'status': status,
                       'legacy': deepcopy(old), 'legacy_source': legacy_source,
                       'current_bound': bound, 'current_witness': witness,
                       'decisive_evidence': decisive,
                       'upper_B_minus_A': upper,
                       'attained_A': witness['attained_A'], 'attained_B': witness['attained_B'],
                       'budget': witness['budget'], 'minimum_ranking_budget_claimed': False,
                       'evidence_origin': evidence_origin,
                       'summary_builder_performs_raw_graph_evaluation': False})
    _require(Counter(x['current_status'] for x in output)
             == {'strict_order_certified': 3, 'reversal_attained': 5, 'unresolved': 1},
             'Unexpected status distribution')
    return output


def validate_current_summary(summary, evidence_bytes, *, evidence_origin, source_locations=None):
    """Reject any field/path/hash/alias that differs from the evidence-bound rows."""
    expected = build_current_summary(evidence_bytes, evidence_origin=evidence_origin,
                                     source_locations=source_locations)
    _require(summary == expected, 'Summary differs from its evidence-bound construction')
