"""Generate manuscript Figure S1 from supplied frozen aggregate diagnostic tables.

The historical output stem "figureE1" is retained for supplementary.tex.
"""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent / "_shared"))

from plot_supplementary_common import (  # noqa: E402
    FIGURE_DIR,
    PROXY_CSV,
    configure_style,
    parse_output_args,
    read_csv,
    save_figure,
)


PREVIEW_DIR = FIGURE_DIR


MODEL_ORDER = [
    "M2 Activity breadth",
    "M3 + FunctionalGCS",
    "M4 + B-F dimensions",
    "M5 + B-F + Persistence",
    "M6 + B-F + Persistence + CONF",
]
MODEL_LABELS = {
    "M2 Activity breadth": "M2 Activity breadth",
    "M3 + FunctionalGCS": "M3 + FunctionalGCS",
    "M4 + B-F dimensions": "M4 + B–F dimensions",
    "M5 + B-F + Persistence": "M5 + PersistenceScore",
    "M6 + B-F + Persistence + CONF": "M6 + CONF",
}
OUTCOME_ORDER = [
    "Same-environment operational proxy",
    "Reviewer-action proxy",
    "OSS Compass core milestone",
]
OUTCOME_LABELS = [
    "Operational\nproxy",
    "Reviewer-action\nproxy",
    "OSS Compass\nmilestone",
]


def generate_proxy_figure(
    rows: list[dict[str, str]],
    *,
    output_dir: Path = FIGURE_DIR,
    preview_dir: Path = PREVIEW_DIR,
) -> None:
    selected = {
        (row["target"], row["model"]): row
        for row in rows
        if row["target"] in OUTCOME_ORDER and row["model"] in MODEL_ORDER
    }
    missing = [
        (outcome, model)
        for outcome in OUTCOME_ORDER
        for model in MODEL_ORDER
        if (outcome, model) not in selected
    ]
    if missing:
        raise ValueError(f"Missing proxy rows: {missing}")

    colors = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00"]
    markers = ["o", "s", "^", "D", "P"]
    x = np.arange(len(OUTCOME_ORDER), dtype=float)
    offsets = np.linspace(-0.24, 0.24, len(MODEL_ORDER))

    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.9), sharex=True)
    metrics = [
        ("fold_auc_mean", "auc_ci_low", "auc_ci_high", "ROC AUC", (0.75, 1.005)),
        ("fold_pr_mean", "pr_ci_low", "pr_ci_high", "PR-AUC", (0.0, 1.02)),
    ]

    for panel_index, (ax, metric) in enumerate(zip(axes, metrics)):
        mean_key, low_key, high_key, ylabel, ylim = metric
        for model_index, model in enumerate(MODEL_ORDER):
            means = np.array(
                [float(selected[(outcome, model)][mean_key]) for outcome in OUTCOME_ORDER]
            )
            lows = np.array(
                [float(selected[(outcome, model)][low_key]) for outcome in OUTCOME_ORDER]
            )
            highs = np.array(
                [float(selected[(outcome, model)][high_key]) for outcome in OUTCOME_ORDER]
            )
            ax.errorbar(
                x + offsets[model_index],
                means,
                yerr=np.vstack([means - lows, highs - means]),
                fmt=markers[model_index],
                color=colors[model_index],
                markeredgecolor="white",
                markeredgewidth=0.45,
                markersize=5.0,
                elinewidth=1.0,
                capsize=2.2,
                label=MODEL_LABELS[model],
                zorder=3,
            )
        ax.set_ylabel(ylabel)
        ax.set_ylim(*ylim)
        ax.grid(axis="y", color="#D9D9D9", linewidth=0.6, alpha=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.text(
            -0.075,
            1.03,
            chr(ord("A") + panel_index),
            transform=ax.transAxes,
            fontsize=10,
            fontweight="bold",
            va="bottom",
        )

    axes[0].set_yticks(np.arange(0.75, 1.01, 0.05))
    axes[1].set_yticks(np.arange(0.0, 1.01, 0.2))
    axes[1].set_xticks(x, OUTCOME_LABELS)
    axes[0].legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.16),
        ncol=3,
        frameon=False,
        columnspacing=1.2,
        handletextpad=0.45,
    )
    fig.subplots_adjust(left=0.10, right=0.99, bottom=0.12, top=0.84, hspace=0.22)
    save_figure(fig, "figureE1", output_dir=output_dir, preview_dir=preview_dir)



def main(argv: list[str] | None = None) -> None:
    args = parse_output_args(__doc__, PREVIEW_DIR, argv)
    configure_style()
    generate_proxy_figure(
        read_csv(PROXY_CSV),
        output_dir=args.output_dir,
        preview_dir=args.preview_dir,
    )
    print(f"Wrote {args.output_dir / 'figureE1.pdf'}")
    print(f"Wrote {args.preview_dir / 'figureE1.png'}")


if __name__ == "__main__":
    main()
