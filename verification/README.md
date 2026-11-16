# Verification entries and historical records

For the current combined ESE release, start at the root [README](../README.md), [reproduction guide](../docs/reproduction.md) and [verification levels](../docs/verification.md).

| Entry | Use in the ESE release |
|---|---|
| `verify_ese_release.py` | Current release file/hash and document-target check, including the frozen N/C reference inventory. It does not rerun scientific methods. |
| `check_results.py --run observed_run` | Current retained npm result check without a legacy PDF dependency. Pass a different completed run directory to check fresh outputs. |
| `verify_current.py`, `check_paper_results.py` | Historical document-bound checks. They require the old root `paper.pdf`, which is not distributed in this release, and must not be used as current quick checks. |
| Dated JSON receipts, historical test scripts and logs | Preserved evidence for the specific versions and execution scopes they record. Their old paper hashes, URLs, labels and test outcomes are not current manuscript metadata or newly executed checks. |

The old root `MANIFEST.json` and `RELEASE_MANIFEST.json` retain their historical scope. Current files are listed in `ESE_RELEASE_MANIFEST.json`; unchanged internal scientific manifests still apply. See [archive boundaries and corrections](../docs/historical-archives.md) before following older instructions. Do not rewrite historical receipts to make them appear to validate a newer paper or release.

For N/C comparisons and raw-input audits, use the [documented completion criteria](../docs/verification.md). A process exit code of zero or a saved aggregate receipt alone does not establish complete independent verification.
