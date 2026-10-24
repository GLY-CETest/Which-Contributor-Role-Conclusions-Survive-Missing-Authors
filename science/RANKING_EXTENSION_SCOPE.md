# Historical ranking-extension explanation, before the final resource certificate

This preserved explanation describes an intermediate stage. Its statement below that DEV–MER versus All-six is unresolved is superseded for R and T by the current resource certificates. The current full-domain maximum upper bounds are R −45 and T −93; P +10 remains unresolved. R has 4 certified and 5 reversed adjacent relations. See the root README/CLAIM_MAP and current observed_run/ranking summaries. The restricted injective optimum −54 remains valid and is not an unrestricted maximum.

# Current ranking extensions and the remaining boundary

Two new complete R assignments reverse previously unresolved adjacent comparisons. The 808-object assignment attains COM–CHE 1,164 versus REP–CHE 1,165; the 282-object assignment attains DEV 622 versus REP–COM–CHE 623. Each covers all 3,037 missing objects in all 100 graphs, preserving fixed known authors, topology and population. These budgets are attained witnesses, not proven minima.

The current 808 assignment is reconstructed independently by the deterministic quota constructor in `canonical/`; it does not start from the retained optimized assignment. Its 754-object base has 632 DEV-gaining commits, 90 MER-gaining commits, 14 reviews and 18 Issues, followed by 54 further Issues. Independent object/edge evaluation and the explicit account-stage comparison check the resulting roles and complete assignment.

The separate 282 reconstruction starts from the retained old complete assignment, recomputes single-object signed gains on raw graphs, and selects originally external objects and previously unused recipients. It checks every account's entire role set using actor-local and global object/edge implementations, then compares with the stored full witness. Its originally internal assignments remain unchanged. The old and extended assignments are injective; the equality-vector guard in INJECTIVE_COMPLETION_PROOF.md applies. Signed effects compose because each actor's object-author equality vector agrees with its singleton extension, not merely because nonrecipients remain unchanged.

The 808 construction adds 54 Issues, each a comparison object excluded by the older safe-direct filter. The 282 construction adds 90 Comments and 42 Issues. This extends sufficient construction coverage. It does not show that historical safe bounds or optimizer results were incorrect.

The previously established universal top-three membership and strict order give a prefix of at least CHE, REP, COM. The 808 completion changes the fourth identity from COM–CHE to REP–CHE, while retaining the first three. Thus the longest identity-and-strict-order prefix guaranteed for every R completion is exactly three; the longest uniform guarantee across R/T/P is also exactly three because R is included. This does not separately establish the longest possible T-only or P-only guarantee.

The DEV–MER versus All-six relation remains unresolved in the unrestricted completion domain. Two negative results concern different restricted subproblems:

* Fixing its old complete witness and allowing only previously unused recipients and originally external objects yields a positive-edge matching and vertex cover of size 174; all gains are one and the starting difference is -228, leaving -54. This is an exact result only for that extension subproblem.
* The all-external injective subproblem permits every missing object and every legal R recipient. Raw enumeration finds 12,469 positive edges, all gain one. Matching and equal-size vertex covers certify maximum injective gain 226. Starting at -280, its best injective difference is -54; full assignments realizing the matching are cross-checked by two raw evaluators. Noninjective coassignments remain untested and are not bounded by this result.

The root `reproduce.py` entry executes the all-external injective diagnostic explicitly. To run just that diagnostic after acquiring inputs, use `python science/code/replay_all_injective_5_63.py --package science --out /new/output` from the package root. It is a restricted-domain diagnostic, not an automatic general search or a general weighted optimizer. The historical endpoint searches are not rerun.

Schema version 2 of the current nine-row summary separates legacy records from selected current witnesses/bounds, with explicit paths and byte hashes; see RANKING_SUMMARY_SCHEMA.md. A derived correction from preserved observed evidence is not a fresh raw-graph replay.
