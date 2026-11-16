# Supplementary technical analyses

This note retains the complete secondary analyses moved from the ESE manuscript's former Appendix A. It concerns the 100 pinned npm graphs and the declared fixed-account completion domains. It is not a new research question, a new experiment, or a claim about the historical identities of missing authors. All paths below are relative to this repository through the displayed links; source identities are fixed by [INPUT_DOWNLOADS.json](../INPUT_DOWNLOADS.json) and [science/INPUT_GRAPHS.json](../science/INPUT_GRAPHS.json).

## Dedicated-noncoding counts

### Definition and assumptions

For one graph, let $a$ be a legal shared-author completion, and let $a_0$ assign every missing eligible object to the external account class. Each object receives one author, shared consistently by all role tests. The counted account set is fixed. Let $Q(a)$ count accounts that have at least one of reporter (REP), commenter (COM), or reactor (CHE, stored as `cheerleader` in released data), and none of developer (DEV), merger (MER), or reviewer (REV). Thus a roleless account is not counted by $Q$. Write $Q_0=Q(a_0)$.

The following local notation is specific to this count analysis:

| Symbol | Meaning in one graph |
|---|---|
| $q$ | Number of missing Commit/Pull/Review objects, which can supply coding roles |
| $s$ | Number of missing Issue/Comment objects |
| $e$ | Number of counted accounts with no role at the all-external anchor |
| $m=q+s$ | Number of all missing eligible objects |

Under R in the audited corpus, every missing Comment has a qualifying parent. This assumption and the fixed-account domain are necessary for the endpoint construction below. These counts concern account-project instances when pooled; they do not deduplicate people across projects.

### R bounds and attaining constructions

The exact minimum and maximum values satisfy

$$
\max(0,Q_0-q)\ \leq\ Q(a)\ \leq\ Q_0+\min(e,s).
$$

**Lower endpoint.** Existing coding membership persists under R. A dedicated-noncoding account can leave the dedicated category only by receiving an object supplying a coding role; there are $q$ such missing objects. Assign coding objects to distinct dedicated accounts, up to $\min(q,Q_0)$ recipients, and leave every other missing object external. The attained count is $\max(0,Q_0-q)$.

**Upper endpoint.** Existing coding accounts cannot become dedicated-noncoding. A new dedicated account must therefore be an anchor-empty account receiving a noncoding object. There are at most $e$ possible recipients and $s$ such objects. Assign Issue/Comment objects to distinct empty accounts, up to $\min(e,s)$ recipients, leaving every coding object and remaining missing object external. Each such object supplies a noncoding role under R and the qualifying-parent condition. This attains $Q_0+\min(e,s)$.

Project-local assignments can be combined because the audited missing-object addresses are globally distinct and have no conflicting known authors in another graph. Sum the graphwise endpoints, rather than substituting pooled $q,s,e$ into a single graph formula.

| Interpretation | All-external anchor $Q_0$, pooled | Lower value | Upper value | Meaning |
|---|---:|---:|---:|---|
| R | 24,334 | 22,838 | 24,459 | Exact minimum and maximum, each attained |
| T | 24,108 | 22,331 | 24,411 | Conservative outer interval; endpoints not claimed exact |
| P | 23,700 | 21,938 | 23,921 | Conservative outer interval; endpoints not claimed exact |

The T/P intervals intersect locality bounds with fixed/possible role membership. They do not inherit R's sharpness claim. The retained T/P low candidates attain 22,622/22,229, respectively, as recorded in the saved verification; these candidates do not establish that either conservative lower bound is attainable.

Only **2,876 account-project identities** remain dedicated under every R completion. This differs from the minimum pooled count 22,838: a count guarantee need not preserve the same identities. In graphs without missing coding objects, the anchor's dedicated accounts remain dedicated; where at least one coding object is missing, any particular dedicated account can receive it. Summing the former anchor counts gives 2,876 in the retained per-graph rows.

Both the exact R analysis and the coarse lower bound $Q_0-m$ certify a positive dedicated count in the **same 89 projects**. Ten other projects have positive anchor counts but can reach zero; one project's anchor count is already zero. Sharper count endpoints therefore add precision without adding a presence classification. The ten positive-anchor projects that can reach zero are listed in the saved R summary.

### Complete data and verification records

| Material | Location and interpretation |
|---|---|
| Per-graph count comparison | [NC_per_graph.csv](../observed_run/majority/historical/fresh/tables/NC_per_graph.csv): 100 rows; anchor, missing-object count, coarse lower/upper and role lower/upper |
| R detailed counts and object supplies | [INDEPENDENT_R_ROWS.json](../observed_run/majority/historical/fresh/baseline_R/INDEPENDENT_R_ROWS.json): each row defines baseline/minimum/maximum dedicated counts, coding/noncoding missing supplies and empty accounts |
| R complete endpoint assignments | [INDEPENDENT_R_ASSIGNMENTS.json](../observed_run/majority/historical/fresh/baseline_R/INDEPENDENT_R_ASSIGNMENTS.json): graph keys such as `00`, with `minimum` and `maximum` complete object assignments; `-1` is external |
| R summary | [INDEPENDENT_R_SUMMARY.json](../observed_run/majority/historical/fresh/baseline_R/INDEPENDENT_R_SUMMARY.json): pooled counts, 89 positive guarantees, ten named zero-reaching projects |
| Saved parent-certificate replay | [PARENT_CERTIFICATE_VERIFICATION.json](../observed_run/majority/historical/fresh/baseline_R/PARENT_CERTIFICATE_VERIFICATION.json): 200 endpoint certificates across 100 projects and their recorded checks |
| R endpoint checker source | [verify_noncoding_endpoints.py](../science/reference/baseline/ebce_next_20261010/independent/verify_noncoding_endpoints.py) |
| Parent-certificate checker source | [replay_parent_nc_certificates.py](../science/reference/baseline/ebce_next_20261010/independent/replay_parent_nc_certificates.py) |
| T/P conservative bounds | [WEAKEST_DECOMPOSITION_VERIFICATION.json](../observed_run/majority/historical/fresh/baseline_TP/WEAKEST_DECOMPOSITION_VERIFICATION.json), keys `T`/`P` and their `Q0`, `Q_safe_lower_bound`, `Q_safe_upper_bound` fields |
| T/P retained low candidates | [NC_LOW_CANDIDATE_ASSIGNMENTS.json](../observed_run/majority/historical/fresh/baseline_TP/NC_LOW_CANDIDATE_ASSIGNMENTS.json); these are candidates, not exact-minimum certificates |
| Saved supplementary checks | [SUPPLEMENTARY_VERIFICATION.json](../observed_run/majority/historical/fresh/tables/SUPPLEMENTARY_VERIFICATION.json), notably `gains/noncoding_R` |

These files are retained execution evidence. The [migration check record](data/supplementary-migration-check.json) records value and source-hash comparisons; the document migration did not rerun the full raw-graph endpoint experiment. Direct use of historical checker sources requires their documented staged environment; the [reproduction guide](reproduction.md) supplies supported entry points.

## DEV-only versus REP-CHE: 293/294 minimum budgets

This is a secondary pairwise ranking analysis under **R with its fixed-account domain**. Let $H_{\mathrm{DEV}}(a)$ count accounts whose exact role configuration is DEV only, and $H_{\mathrm{REP-CHE}}(a)$ count accounts whose exact configuration is REP and CHE. Define

$$
G(a)=H_{\mathrm{DEV}}(a)-H_{\mathrm{REP-CHE}}(a).
$$

At the all-external anchor, $G(a_0)=800-1093=-293$. The target is $G(a)\geq0$ for a tie-or-better and $G(a)>0$ for a strict reversal of this pair. The budget counts internally assigned missing objects, not accounts or author-recovery costs.

Permanent developer/reporter membership prevents an account from moving between these two configurations under R. Consequently, one receiving account's positive contribution to the signed difference is at most one; recipient locality leaves every account receiving no internal object unchanged. For a completion assigning $k$ missing objects internally, there are at most $k$ receiving accounts, giving

$$
G(a)\leq -293+k.
$$

Thus a tie requires at least 293 internal assignments and a strict reversal requires at least 294. The retained complete assignments attain both:

| Target | Internally assigned objects | DEV-only | REP-CHE | $G$ |
|---|---:|---:|---:|---:|
| Tie | 293 | 837 | 837 | 0 |
| Strict reversal | 294 | 837 | 836 | 1 |

The necessary bound and attaining complete assignments together establish these minima. They concern this pair only, not every possible change in DEV's rank, other role interpretations, or the fourth/fifth 802/803 problem. The number 293 here is also unrelated to the 293 additional endpoint attestations in controlled masking.

- [Complete 293-object assignment](../science/reference/baseline/ebce_next_20261010/analysis/ranking_293_assignments.json).
- [Complete 294-object assignment](../science/reference/baseline/ebce_next_20261010/analysis/ranking_294_assignments.json).
- [Saved independent order verification](../observed_run/majority/historical/fresh/baseline_R/ORDER_BOUND_VERIFICATION.json), field `minimum_budget_parent_witnesses`.
- [Saved ranking verification](../observed_run/majority/historical/fresh/baseline_R/RANKING_VERIFICATION.json).
- [Independent minimum-ranking certificates](../observed_run/majority/historical/fresh/baseline_R/INDEPENDENT_MINIMUM_RANKING_CERTIFICATES.json).

Each assignment file contains 100 graph records, a pinned source hash, and a total map over that graph's missing objects. Node indices identify positions in the pinned graph's `sortedNodeAddresses` array; `-1` denotes the external class. Unassigned historical authors are not inferred.
