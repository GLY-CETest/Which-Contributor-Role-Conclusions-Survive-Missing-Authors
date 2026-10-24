# T/P remaining pair: pre-computation derivation and bounded census

Written before this follow-up's corpus computation. It is a retrospective, source-exposed follow-up, not a preregistered study. It follows ROOT_BOUNDED_PLAN.txt without broadening models, data, pair, resources, or subset family. The current ecca0 manuscript, 17-stage package, and their review remain untouched.

## Domain and literal routes

Same 100 pinned graphs. T and P count present USER accounts only; present BOTs remain valid known authors and other-author witnesses, but are not counted/eligible internal recipients. Each missing eligible object gets one USER or EXTERNAL. Known authors, topology, qualifying parents, and merge flags remain fixed. Verify all graph hashes, known unique-author conditions, and at most one qualifying Comment parent. Every actual missing Comment has a qualifying parent; this must be checked, not presumed by the parser.

Direct routes in both models: Issue→REP; Pull and unmerged Commit→DEV; merged Commit→MER; Review→REV.

Comment routes, with own-parent precedence:

| Parent | Own T/P | Other T | Other P |
|---|---|---|---|
| Issue | REP | COM | COM |
| Pull | DEV | none | REV |
| Review | REV | none | none |
| No qualifying parent | none | none | none |

CHE uses qualifying reaction targets Issue/Pull/Review/Comment, testing the target object's author (not a Comment's parent's author). Commit reactions do not qualify. The anchor completes every missing author to EXTERNAL; missing is not left empty.

## Lemma 1: CHE cannot be gained; a positive event is one unit

At the anchor every missing reaction target is already other-authored. Sending it to the actor may remove that CHE witness; sending it elsewhere preserves otherness. Known targets never change. Thus final CHE implies anchor CHE.

Let g(q)=1[q=all6]−1[q={DEV,MER}]. An anchor DEV–MER account has no CHE and cannot become all6. Its positive delta can only be −1→0, a departure. A new all6 event must have anchor CHE, q≠all6, and has 0→1. These classes are disjoint; no +2 event is possible. For any completion, F−F_anchor is at most the number of positive accounts. Negative deltas need not be modeled by the upper bound.

## Lemma 2: every positive DEV–MER departure contains a positive singleton

Anchor DEV and MER have persistent fixed direct witnesses in both models. For DEV, an own-Pull Comment has a known-own Pull which itself witnesses DEV; MER is directly witnessed. Therefore departure requires a newly present REP, REV, COM, or CHE. CHE cannot be gained.

- New REP either comes from a received Issue, whose singleton is already positive, or an own-Issue Comment. A known-own Issue would have supplied anchor REP, contradicting DEV–MER. A missing own Issue must itself be received and is positive alone.
- New REV in T comes from a received Review, or an own-Review Comment whose missing Review parent must itself be received (known-own Review contradicts the anchor). In P it may additionally come from an other-Pull Comment. A known-owned Comment on a missing Pull would already supply anchor REV, contradicting DEV–MER. Thus a newly gained other-Pull REV not already handled requires receiving a missing Pull Comment whose parent is not known-own. That Comment alone keeps any missing parent external and gives REV.
- New COM must arise from a received other-Issue Comment. A known-owned Comment on a missing Issue already gave anchor COM; receiving its parent can remove this route, not create it. The received Comment alone remains other to any missing parent and gives COM. A known-own Issue would contradict anchor REP, and cannot become other.

The exact positive singleton alternatives E_u can therefore be computed by literal one-object role evaluation: missing Issue/Review, productive Issue Comment, and under P productive other-Pull Comment. Missing Pull/Commit only reinforce DEV/MER; other-Review Comments, T other-Pull Comments, and unqualified Comments do not independently produce a new role. All alternatives lie in the six listed resource classes. Positive sets are not upward closed (adding a Comment's parent can remove its other-role route); the proof uses only the contained-singleton property.

P's anchor REV need NOT persist generally: receiving a missing Pull can change an already authored other-Pull Comment from REV to DEV. This lemma does not assume REV persistence; its departure anchor has no REV.

## Lemma 3: necessary OR-pools for new all6

An entrant must have anchor CHE and not already be all6. For each role absent at the anchor use the following necessary pool of received objects:

- DEV: missing Pulls or unmerged Commits.
- REP: missing Issues.
- MER: missing merged Commits.
- COM: missing Issue Comments whose parent is not known-own.
- REV under T: missing Reviews.
- REV under P: missing Reviews **OR** missing Pull Comments whose parent is not known-own.

The first three roles cannot be acquired for free through own-parent Comments: a known-own parent already supplies its direct role; a missing-own parent must itself be received. The same reasoning covers T REV and the own-Review route in P. A newly gained other-Pull REV in P requires receipt of a missing Pull Comment, since known-owned Comments on missing Pulls already provide that REV at the anchor. COM follows the same argument on Issue Comments.

Discard an entrant candidate only if one necessary OR-pool is empty. Do not require rolewise choices to coexist, do not assume an anchor P REV persists, and do not remove additional joint-infeasible COM/CHE candidates. Conservative overinclusion is intentional.

## Six resources and 63 bounds

The six disjoint classes are DEV, REP, MER, REVIEW, ISSUE_COMMENT, PULL_COMMENT. Comments with a Review or no qualifying parent are outside this selected family; they remain permitted completion objects and may affect CHE, but are not necessary sources of a new positive role in this target. Count all missing objects and preserve them in the denominator; do not drop them from the completion domain.

For each nonempty class subset T (exactly 63), form the actual object union M_T.

- Charge departure u iff E_u is nonempty and **all** E_u lies in M_T.
- Charge entrant candidate u iff **at least one entire necessary OR-pool** lies in M_T. In P, a nonempty Review∪eligible-Pull-Comment REV pool is not charged merely because one branch intersects T.
- All other candidates are free, including locally/jointly infeasible ones.

Each charged positive account must receive at least one M_T object. Single authorship makes these chosen objects distinct across accounts. With c charged candidates and f free candidates, positive gain≤f+min(c,|M_T|). Actual object unions, not sums of overlapping OR-pool sizes, define supply. Minimize among the fixed 63 bounds per graph and sum with that model's anchor F.

## Execution boundary and required output

Inputs are the original recovered graph bytes under ebce_review_20261022_1330/rerun_20261022_1423/role-reproduction, pinned by corrected_release_20261022/role-reproduction/EXPECTED_SCIENTIFIC_INPUTS.json (SHA256 795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b). Only this new research directory may be written.

Before corpus computation: independently review these implications and check small literal T/P fixtures, including BOT otherness, P REV loss, own-parent routes, missing parents, and the partial-OR charging trap.

Then produce all 2×100 rows, including zero-candidate and nonnegative-bound rows: USER/BOT denominators, all missing-object counts, anchor full histograms, resource object sets, departure E sets, entrant OR-pools, all 63 bounds, and selected charged/free/resource lists. No optimizer, solver, author-completion world enumeration on corpus, or expansion beyond this family.

If a model's pooled bound is nonnegative: keep UNKNOWN and stop for that model. If negative: obtain independent raw/certificate audit before suggesting integration. No exact endpoint, minimum budget, extra resource family, or after-the-fact candidate tightening is authorized. All current package/manuscript/review files remain unchanged.
