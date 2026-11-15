Reproduce the revised ranking figure
====================================

Requirements: Python >= 3.10 and matplotlib==3.10.8, matching the package-root
requirements-figures.txt.
Install the plotting dependency in your own virtual environment:
  python -m pip install -r requirements-figures.txt

From the reproduction package root:
  python revision_validation/rank_figure/render_rank_figure.py --package-root . --out ../rank_figure_replay

The output directory must be new and outside this package. The command creates
published_rank_guarantees.pdf, published_rank_guarantees.png and FIGURE_DATA.json.
Run without Python's -O option because assertions validate the evidence.

The left-hand matrix reads the retained observed_run/ranking/CURRENT_* summaries
and checks their promotion hashes. Its nine relations and all 27 status labels
are unchanged. The right-hand panel reads the new result from:
  revision_validation/domain_sensitivity/budget/results/RESULTS.json

It uses the verified minimum strict-reversal budget 803, minimum tie budget 802,
and the full strict-witness histogram: COM-CHE=1165 and REP-CHE=1166. The renderer
checks the top-six identities, strict order and rank positions. Anchor counts
1900 and 1093 come from the retained R ranking summary. No historical result is
rewritten, and the older sufficient 808-object construction remains available.

The budget proof and raw-object assignment verification are performed by the
domain-sensitivity budget producer, not by this plotting script. See that
directory's instructions to reproduce them. Rendering only reads their result.
The FIGURE_DATA.json file records all source hashes, matrix statuses, counts,
the renderer hash, Python/matplotlib versions and output hashes. The final PDF
has no author identity or creation timestamp in its document metadata.

The visual design follows the retained figures/render_rank_figure.py. The
revised renderer is separate so historical reproducibility is preserved.
