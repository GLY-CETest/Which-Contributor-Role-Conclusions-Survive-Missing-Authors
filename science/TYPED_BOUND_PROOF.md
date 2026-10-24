# Independent typed supply bound for COM-only minus REP-only

## Target and definitions

COM means commenter and REP means reporter. For a graph and model R/T/P, let
`a` and `b` count pure REP and pure COM accounts at the attained all-external
completion. Each missing eligible object receives one counted account or an
external value. Known authors and all topology remain fixed. Let `c` be the
number of missing COMMENT objects and `k` the number of missing COMMIT, PULL,
and REVIEW objects. Missing ISSUE objects are deliberately excluded from `k`.

Let `R′` upper-bound the number of anchor pure REP accounts that can cease to
be pure REP. Let `C′` upper-bound the number of anchor non-pure-COM accounts
that can become pure COM. Then, for every single shared completion,

\[
\mathrm{COMonly}-\mathrm{REPonly}
\le b-a+\min\{k+c,\ R′+\min(c,C′)\}.
\]

## Proof

Write the account contribution as `f = 1[pure COM] - 1[pure REP]`.

1. **An anchor REP role is fixed.** Its witness is either known authorship of an
   ISSUE, or known authorship of a COMMENT on an ISSUE whose known author is
   the same account. Missing objects assigned external cannot create the
   latter own-membership witness. Consequently any account with anchor REP
   keeps REP under every completion. In particular pure REP cannot turn
   directly into pure COM. Every account's positive change in `f` is at most 1.

2. **New pure COM requires a missing COMMENT recipient.** A final pure COM
   account cannot receive any missing ISSUE, COMMIT, PULL, or REVIEW: direct
   authorship would immediately add a non-COM role. If it also receives no
   missing COMMENT, recipient locality makes its entire profile equal to the
   all-external anchor. Thus the number of new pure COM accounts is at most
   `min(c,C′)`.

3. **ISSUE cannot increase this target.** With all other assignments fixed,
   change one missing ISSUE from external to account `u`. Only `u` changes:
   it gains REP, while own/other comparisons can remove COM or REA and can
   add further REP. It cannot acquire a new non-REP role. It therefore cannot
   become pure COM, and if previously pure REP it remains pure REP. Its `f`
   cannot increase. More generally, an account receiving only missing ISSUE
   objects cannot make a positive contribution change from the anchor.
   Therefore every positively changing account must receive at least one of
   the `k+c` non-ISSUE missing objects. Distinct accounts cannot share the same
   object's assigned authorship, so there are at most `k+c` such accounts.

4. The positive changes are exclusively (i) anchor pure REP losing purity,
   at most `R′` accounts, or (ii) new pure COM, at most `min(c,C′)` accounts.
   These classes are disjoint by step 1. Ignore negative changes and combine
   this count with step 3 to obtain the bound.

The argument applies to all three declared role models. In complete assignments
the own/other tests have the necessary nonempty author witnesses; known BOT
authors remain valid witnesses in T/P, although BOT accounts are uncounted.

## Independent computation

`compute.py` reads SourceCred node indices and present nodes, valid AUTHORS,
HAS_PARENT, MERGED_AS, and REACTS edges directly. It checks the fixed census
has neither eligible multi-author objects, dangling/invalid-only known AUTHORS,
nor multiple qualifying parents per COMMENT. It reconstructs all six roles.

A separate complete-graph evaluator computes anchor roles and common assignment
replays. The symbolic evaluator expresses each account's role as a DNF over
`x_o := [missing object o is assigned to this account]`. Terms contain at most
two literals: a COMMENT's authorship and its parent's own/other condition.
Reaction terms may contain a negative literal. All-external means all variables
false. Every Boolean valuation for a single account is realizable by assigning
its true objects to that account and all other objects external.

For each role, nonempty normalized DNF gives exact single-account possibility.
Negating the DNF produces 2-CNF; unsatisfiability gives exact single-account
necessity. To test possible pure COM, require absence of the other five roles
and separately test each possible COM witness as assumptions. This is an exact
single-account test using 2-SAT. `R′` is also exact per account: anchor pure REP
has fixed REP, and can lose purity iff any non-REP role is possible.

For comparison, `C′_envelope` counts anchor non-pure-COM accounts whose possible
role ceiling contains COM and whose necessary role floor contains no non-COM
role. This envelope can overcount when individually possible roles depend on
incompatible assignments. It remains a valid upper bound. Neither the exact
per-account count nor its envelope claims that all counted accounts can attain
their desired profiles simultaneously. The typed object supply bound remains
valid for all common completions precisely because it only uses upper bounds
on how many accounts can contribute positive changes.

## Outputs and validation

- `per_graph.csv`: all 100 graphs × R/T/P, exact `R′`, exact and envelope `C′`,
  type supplies, anchor counts, and graphwise universal upper bounds.
- `per_account_envelopes.csv`: all account-project-model profiles, exact role
  necessity/possibility, and pure-COM feasibility indicators.
- `totals.json`: pooled sums of the **graphwise** bounds, plus census and anchor
  checks. Summing graphwise bounds is valid since graphs have separate fixed
  completion domains. These are upper bounds, not optimization optima.
- `run.log`: executable run record.

The 2-SAT routine was independently checked against exhaustive truth tables for
10,000 deterministic random CNFs with at most six variables. The full graph
evaluator and symbolic evaluator are compared at every anchor and on up to
four deterministic common completions per graph/model (one random allocation
plus three all-to-one allocations). Each replay also checks the role floor,
role ceiling, REP persistence, and typed bound. Sampling checks implementation;
the universal claim comes from the proof above, not from sampling.

