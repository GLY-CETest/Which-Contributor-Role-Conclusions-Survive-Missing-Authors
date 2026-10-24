#!/usr/bin/env python3
"""Independent R/T/P reconstruction and typed COM-only minus REP-only bound.

Inputs are only the fixed raw JSON graphs. No prior implementation/results read.
For each account, an exact role DNF is built over x_o := [author(o)==account].
Every Boolean valuation for one account is realizable by assigning false objects
external, so role possibility/universality and pure-role 2-SAT checks are exact
per account. They do not assert joint realizability across accounts.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, pathlib, random

ROLES = ('DEV', 'REP', 'MER', 'REV', 'COM', 'REA')
ELIGIBLE = {'ISSUE', 'PULL', 'REVIEW', 'COMMIT', 'COMMENT'}
PARENTS = {'ISSUE', 'PULL', 'REVIEW'}
REACTABLE = PARENTS | {'COMMENT'}
EXT = -1


def load_graph(path):
    raw = path.read_bytes()
    g = json.loads(raw)[1]['graphJSON'][1]
    addresses = g['sortedNodeAddresses']
    present = {n['index'] for n in g['nodes']}
    typ = {i: addresses[i][2] for i in present}
    accounts = {i for i in present if addresses[i][:3] == ['sourcecred','github','USERLIKE']
                and addresses[i][3] in {'USER', 'BOT'}}
    raw_authored = set()
    authors = collections.defaultdict(set)
    parents = collections.defaultdict(set)
    reactions = collections.defaultdict(set)
    merged = set()
    for e in g['edges']:
        et, src, dst = e['address'][2], e['srcIndex'], e['dstIndex']
        if et == 'AUTHORS':
            raw_authored.add(dst)
        if src not in present or dst not in present:
            continue
        if et == 'AUTHORS' and src in accounts:
            authors[dst].add(src)
        elif et == 'HAS_PARENT' and typ[src] == 'COMMENT' and typ[dst] in PARENTS:
            parents[src].add(dst)
        elif et == 'MERGED_AS' and typ[src] == 'PULL' and typ[dst] == 'COMMIT':
            merged.add(dst)
        elif et == 'REACTS' and src in accounts and typ[dst] in REACTABLE:
            reactions[src].add(dst)
    eligible = {i for i in present if typ[i] in ELIGIBLE}
    missing = sorted(eligible - raw_authored)
    missing_set = set(missing)
    missing_counts = collections.Counter(typ[i] for i in missing)
    invalid_only = [i for i in eligible & raw_authored if not authors[i]]
    multiauthored = [i for i in eligible if len(authors[i]) > 1]
    multi_parent = [i for i in parents if len(parents[i]) > 1]
    # These are checked facts of the fixed census, not assumptions silently used.
    assert not invalid_only, (path.name, 'dangling/invalid-only AUTHORS', invalid_only)
    assert not multiauthored, (path.name, 'multiple authors', multiauthored)
    assert not multi_parent, (path.name, 'multiple qualifying parents', multi_parent)
    by_author = collections.defaultdict(list)
    for o in eligible - missing_set:
        for u in authors[o]:
            by_author[u].append(o)
    return dict(path=path, sha256=hashlib.sha256(raw).hexdigest(), addresses=addresses,
                present=present, typ=typ, accounts=accounts, authors=authors,
                parents=parents, reactions=reactions, merged=merged, eligible=eligible,
                missing=missing, missing_set=missing_set, missing_counts=missing_counts,
                by_author=by_author)


def population(g, model):
    return sorted(u for u in g['accounts'] if model == 'R' or g['addresses'][u][3] == 'USER')


def direct_role(g, o):
    t = g['typ'][o]
    return {'ISSUE':'REP','PULL':'DEV','REVIEW':'REV'}.get(t,
            ('MER' if o in g['merged'] else 'DEV') if t == 'COMMIT' else None)


def comment_role(model, parent_type, own, other):
    if own:
        return {'ISSUE':'REP','PULL':'DEV','REVIEW':'REV'}[parent_type]
    if other:
        if model == 'R' or parent_type == 'ISSUE':
            return 'COM'
        if model == 'P' and parent_type == 'PULL':
            return 'REV'
    return None


def evaluate(g, model, assignment):
    """Direct complete-graph evaluator, separate from the symbolic DNF evaluator."""
    users = population(g, model)
    roles = {u:set() for u in users}
    auth = {o: ({assignment.get(o, EXT)} if o in g['missing_set'] else g['authors'][o])
            for o in g['eligible']}
    for o in g['eligible']:
        for u in auth[o]:
            if u not in roles:
                continue
            direct = direct_role(g, o)
            if direct:
                roles[u].add(direct)
            if g['typ'][o] == 'COMMENT':
                for p in g['parents'][o]:
                    own = u in auth[p]
                    other = not own and (model == 'R' or bool(auth[p]))
                    r = comment_role(model, g['typ'][p], own, other)
                    if r:
                        roles[u].add(r)
    for u in users:
        for o in g['reactions'][u]:
            if u not in auth[o] and (model == 'R' or bool(auth[o])):
                roles[u].add('REA')
    return roles


def role_dnf(g, model, u, var):
    out = {r:set() for r in ROLES}
    def add(r, *literals):
        if r is None or any(x is False for x in literals):
            return
        term = set(x for x in literals if x is not True)
        if any(-x in term for x in term):
            return
        if not term:
            out[r] = {()}
        elif () not in out[r]:
            out[r].add(tuple(sorted(term)))
    for o in g['by_author'][u] + g['missing']:
        authored = var[o] if o in var else True
        r = direct_role(g, o)
        if r:
            add(r, authored)
        if g['typ'][o] == 'COMMENT':
            for p in g['parents'][o]:
                if p in var:
                    own, other = var[p], -var[p]
                else:
                    own = u in g['authors'][p]
                    other = not own and (model == 'R' or bool(g['authors'][p]))
                pt = g['typ'][p]
                add({'ISSUE':'REP','PULL':'DEV','REVIEW':'REV'}[pt], authored, own)
                if model == 'R' or pt == 'ISSUE':
                    add('COM', authored, other)
                elif model == 'P' and pt == 'PULL':
                    add('REV', authored, other)
    for o in g['reactions'][u]:
        if o in var:
            add('REA', -var[o])
        elif u not in g['authors'][o] and (model == 'R' or g['authors'][o]):
            add('REA', True)
    return out


def sat2(clauses, assumptions=()):
    """Satisfiability of clauses of length at most two; iterative Kosaraju."""
    clauses = list(clauses) + [(lit,) for lit in assumptions]
    if any(not c for c in clauses):
        return False
    adj, rev = collections.defaultdict(list), collections.defaultdict(list)
    vertices = set()
    def edge(a, b):
        adj[a].append(b); rev[b].append(a); vertices.update((a,b))
    for c in clauses:
        a, b = (c[0],c[0]) if len(c) == 1 else c
        edge(-a,b); edge(-b,a)
    visited, order = set(), []
    for start in vertices:
        if start in visited:
            continue
        visited.add(start)
        stack = [(start,iter(adj[start]))]
        while stack:
            v, neighbors = stack[-1]
            w = next(neighbors, None)
            if w is None:
                stack.pop(); order.append(v)
            elif w not in visited:
                visited.add(w); stack.append((w,iter(adj[w])))
    component = {}
    for start in reversed(order):
        if start in component:
            continue
        ident = start
        component[start] = ident
        stack = [start]
        while stack:
            v = stack.pop()
            for w in rev[v]:
                if w not in component:
                    component[w] = ident; stack.append(w)
    return all(component[v] != component.get(-v) for v in vertices)


def absence_clauses(terms):
    return [tuple(-lit for lit in term) for term in terms]


def envelopes(dnf):
    possible = {r for r in ROLES if dnf[r]}
    fixed = {r for r in ROLES if not sat2(absence_clauses(dnf[r]))}
    return fixed, possible


def can_pure(dnf, role, fixed, possible):
    if role not in possible or fixed - {role}:
        return False
    clauses = [c for r in ROLES if r != role for c in absence_clauses(dnf[r])]
    return any(sat2(clauses, term) for term in dnf[role])


def symbolic_eval(dnf, true_variables):
    return {r for r in ROLES if any(all((lit in true_variables) if lit > 0
                       else (-lit not in true_variables) for lit in term) for term in dnf[r])}


def analyze(g, model, account_rows):
    users = population(g, model)
    var = {o:i+1 for i,o in enumerate(g['missing'])}
    anchor = evaluate(g, model, {})
    # Deterministic common completions check both the full evaluator and all DNFs.
    rng = random.Random(g['path'].name + model)
    assignments = []
    if var:
        assignments.append({o:rng.choice(users+[EXT]) for o in var})
        recipients = rng.sample(users, min(3,len(users)))
        assignments.extend({o:u for o in var} for u in recipients)
    replays = [evaluate(g, model, assignment) for assignment in assignments]
    a = b = r_prime = c_prime = c_envelope = 0
    for u in users:
        dnf = role_dnf(g, model, u, var)
        assert symbolic_eval(dnf, set()) == anchor[u], (g['path'].name,model,u,'anchor mismatch')
        fixed, possible = envelopes(dnf)
        assert fixed <= anchor[u] <= possible
        for assignment, replay in zip(assignments,replays):
            tv = {var[o] for o in var if assignment.get(o,EXT) == u}
            assert symbolic_eval(dnf, tv) == replay[u], (g['path'].name,model,u,'replay mismatch')
            assert fixed <= replay[u] <= possible
        is_rep = anchor[u] == {'REP'}
        is_com = anchor[u] == {'COM'}
        if is_rep:
            assert 'REP' in fixed, (g['path'].name,model,u,'REP persistence failure')
        lose_rep = is_rep and bool(possible - {'REP'})
        possible_com = can_pure(dnf, 'COM', fixed, possible)
        envelope_com = 'COM' in possible and fixed <= {'COM'}
        assert not possible_com or envelope_com
        assert not (is_rep and possible_com)
        a += is_rep; b += is_com; r_prime += lose_rep
        c_prime += (not is_com and possible_com)
        c_envelope += (not is_com and envelope_com)
        account_rows.append(dict(graph=g['path'].name,model=model,node=u,
            login=g['addresses'][u][-1],anchor='|'.join(sorted(anchor[u])),
            fixed='|'.join(sorted(fixed)),possible='|'.join(sorted(possible)),
            anchor_rep_only=int(is_rep),anchor_com_only=int(is_com),
            can_lose_rep_only=int(lose_rep),can_be_com_only=int(possible_com),
            can_be_com_only_envelope=int(envelope_com)))
    c = g['missing_counts']['COMMENT']
    k = sum(g['missing_counts'][t] for t in ('COMMIT','PULL','REVIEW'))
    baseline = b-a
    upper = baseline + min(k+c,r_prime+min(c,c_prime))
    upper_envelope = baseline + min(k+c,r_prime+min(c,c_envelope))
    for assignment,replay in zip(assignments,replays):
        value = sum(v=={'COM'} for v in replay.values())-sum(v=={'REP'} for v in replay.values())
        assert value <= upper
    single = sum(len(r)==1 for r in anchor.values())
    multi = sum(len(r)>=2 for r in anchor.values())
    return dict(graph=g['path'].name,model=model,population=len(users),
                anchor_empty=len(users)-single-multi,anchor_single=single,anchor_multi=multi,
                a_rep_only=a,b_com_only=b,anchor_difference=baseline,
                r_prime_exact=r_prime,c_prime_exact=c_prime,c_prime_envelope=c_envelope,
                c_missing_comment=c,k_missing_commit_pull_review=k,
                missing_issue=g['missing_counts']['ISSUE'],missing_total=len(var),
                typed_upper=upper,typed_upper_envelope=upper_envelope,
                sampled_completions=len(assignments),sha256=g['sha256'])


def write_csv(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--graphs',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent.parent/'raw_graphs')
    parser.add_argument('--out',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows, accounts, census = [], [], collections.Counter()
    paths = sorted(args.graphs.glob('*.json'))
    assert len(paths) == 100, len(paths)
    for j,path in enumerate(paths):
        g = load_graph(path)
        census.update(g['missing_counts'])
        for model in ('R','T','P'):
            rows.append(analyze(g,model,accounts))
        print(f'{j+1:03d}/100 {path.name}',flush=True)
    write_csv(args.out/'per_graph.csv', rows)
    write_csv(args.out/'per_account_envelopes.csv', accounts)
    totals = {}
    for model in ('R','T','P'):
        mr = [r for r in rows if r['model']==model]
        numeric = [key for key,value in mr[0].items() if isinstance(value,int)]
        totals[model] = {key:sum(row[key] for row in mr) for key in numeric}
        totals[model]['anchor_strict_single_majorities'] = sum(r['anchor_single']>r['anchor_multi'] for r in mr)
        totals[model]['graphs_upper_negative'] = sum(r['typed_upper']<0 for r in mr)
        totals[model]['graphs_upper_zero'] = sum(r['typed_upper']==0 for r in mr)
        totals[model]['graphs_upper_positive'] = sum(r['typed_upper']>0 for r in mr)
        totals[model]['graphs_envelope_differs'] = sum(r['c_prime_exact']!=r['c_prime_envelope'] for r in mr)
    result = dict(graphs=len(paths), missing_by_type=dict(census), models=totals,
                  proof='proof.md', account_possibilities='exact per account, not jointly attainable claims',
                  validation='direct evaluator vs symbolic DNF at anchor and deterministic common completions')
    (args.out/'totals.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
