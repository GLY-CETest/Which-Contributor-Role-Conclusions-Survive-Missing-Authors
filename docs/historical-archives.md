# Historical archives and documentation corrections

The current ESE entry points are the [repository README](../README.md), [RQ1–RQ4 evidence map](rq-evidence-map.md), [reproduction guide](reproduction.md) and [ESE release inventory](../ESE_RELEASE_MANIFEST.json). The ESE manuscript is supplied separately; the inventory records its source and PDF hashes. This document distinguishes current instructions from preserved npm/WWW records without rewriting their scientific contents.

## Archive boundaries

| Material | Historical meaning | Current use |
|---|---|---|
| [manuscript/](../manuscript/) | Earlier ACM/WWW TeX sources, conference metadata, old paper structure and URLs | Archived presentation and illustration sources; not the ESE manuscript or template. See its updated [directory notice](../manuscript/README.md). |
| [CLAIM_MAP.md](../CLAIM_MAP.md) | Earlier npm claim-to-evidence table, including old table/figure labels | Historical provenance only; use the ESE RQ map for current presentation numbering. The underlying result files remain usable within their stated domains. |
| [MANIFEST.json](../MANIFEST.json), [RELEASE_MANIFEST.json](../RELEASE_MANIFEST.json) | Original root inventory and old paper hashes | Preserved historical identities. They no longer describe all bytes of the combined ESE checkout after documented navigation edits and additions. |
| [verification/](../verification/) JSON/log records | Checks performed for the dated versions they identify | Retained execution/provenance evidence, not new ESE executions or proof of present online access. See the [verification directory guide](../verification/README.md). |
| [science/PACKAGE_MANIFEST.json](../science/PACKAGE_MANIFEST.json) and nested scientific inventories | Fixed scientific dependencies and reference evidence | Still enforced by scientific runners. These files and their protected dependencies remain unchanged. |
| [additional/reference/](../additional/reference/) | Frozen N/C implementation, registry, pins and historical reference results | Its internal manifest and scientific files remain unchanged. New navigation and component licensing notices live outside this directory. |

The old anonymous address ending in `ebce-reproducibility/` remains in `manuscript/main.tex`, `manuscript/appendix.tex`, `verification/PRESENTATION_REVISION_20261026.json` and `verification/DOMAIN_REVISION_20261026.json`. Those occurrences record the earlier version. The current entry point is the [anonymous replication repository](https://anonymous.4open.science/r/Which-Contributor-Role-Conclusions-Survive-Missing-Authors/), which supersedes the former B452 address. Historical sources and verification receipts retain their original URLs and identities.

## Corrections to frozen scientific documentation

Some old instructions are protected by internal scientific inventories. The corrections below take precedence for using the current release; the old files remain byte-for-byte intact so their scientific dependency checks continue to work.

| Frozen or historical document | Superseded wording | Current interpretation |
|---|---|---|
| [science/README.md](../science/README.md) | The directory "retains the raw graphs" | This code-plus-pins distribution excludes the original graphs and upstream aggregate tables. Obtain them explicitly using root `download_inputs.py`; see [input acquisition](reproduction.md#2-acquire-the-original-npm-inputs). |
| [science/README.md](../science/README.md) | The default entry uses the 808-object witness | This describes the retained pipeline. The current exact 802/803 tie/reversal budgets have a separate [dedicated checker](../revision_validation/domain_sensitivity/budget/check_ranking_budget.py) and [saved results](../revision_validation/domain_sensitivity/budget/results/). See [dedicated checks](reproduction.md#4-dedicated-npm-sensitivity-and-overlap-checks). |
| [tp_remaining_order/INTEGRATION.md](../science/tp_remaining_order/INTEGRATION.md) | "no promotion has been performed" and instructions for a future integration | This is an earlier handoff record. The root pipeline now includes the T/P check and promotion stages. The retained [promotion record](../observed_run/ranking/TP_RESOURCE_PROMOTION.json) records T certification; P remains unresolved under the stated bound. |
| [tp_remaining_order/README.md](../science/tp_remaining_order/README.md) | References to the earlier reviewed checkpoint and its scores | These describe that module's historical provenance, not a review status or quality score for the ESE manuscript. The scoped bounds and module interfaces retain their stated meaning. |
| [science/RANKING_SUMMARY_SCHEMA.md](../science/RANKING_SUMMARY_SCHEMA.md) | Historical Figure 2 and intermediate status labels | The schema already distinguishes intermediate from promoted results. Use the ESE RQ map for current figure numbering and the final `CURRENT_*` summaries for reported outcomes. |

Do not rename `EBCE_WWW_V5_5_1_Graph_Research_20261010`, `ebce_www_20261010` or other source-relative runtime paths merely to remove a venue name: they are referenced by code, input pins and saved records. ACM class/style copyright and license notices are third-party attribution and remain in force. A mismatch in a frozen scientific dependency is a real integrity issue; only the documented legacy **root** inventory mismatch is expected after integration.

## Current and legacy verification entries

Use `python -B verification/verify_ese_release.py` for this release and `python -B verification/check_results.py --run observed_run` for the retained npm targets. The historical `verify_current.py` and `check_paper_results.py` bind to an old root `paper.pdf`, which is not included here; do not use them as current quick checks. Their source and recorded outputs remain unchanged.

File integrity, numerical agreement and independent raw-input checks have different scopes. Follow the [verification guide](verification.md) for exact coverage and success criteria, and [execution scope](execution-scope.md) for which detailed logs are and are not supplied. No documentation refresh constitutes a new scientific execution.
