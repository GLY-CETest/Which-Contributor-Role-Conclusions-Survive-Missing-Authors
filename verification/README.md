# Local verification evidence

`ISOLATED_RUN.json` records the full run in a fresh temporary copy outside the
manuscript project, with no prior generated outputs or private source archive
copied into it. The existing documented Python environment was reused; this was
not a fresh dependency installation or an independent-machine evaluation.

The report includes SHA-256 values for the computational payload actually
tested, unit-test completion, the 20-table diagnostic regression, Phase 1/Phase 2
point-estimate comparisons, and the figure-data checks. Narrative documentation
or the inventory may subsequently be completed without changing that payload.
The final release inventory covers the delivered documentation as well.

`PRIVACY_SCAN.json` records a limited scan for original developer IDs, common
credential/email/path patterns, unexpected file types, and nonempty PDF author
metadata. A separate read-only inspection also found no exact matches to original
account strings of length at least five in the data-table cells. That inspection
does not cover all short aliases, embedded account-like phrases, or numerical
fingerprints. PNG metadata contains Matplotlib software information; PDFs contain
the rendering software and generation time, not named authors.

Neither report grants a license, certifies anonymity, authenticates the original
workbooks to an outside reviewer, or settles ethics, consent, reviewer roles, or
the unavailable early-pilot identifiers. These remain distinct release checks.
