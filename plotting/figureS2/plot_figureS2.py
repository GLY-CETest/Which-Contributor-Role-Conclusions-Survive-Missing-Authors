"""Generate manuscript Figure S2 from supplied frozen aggregate diagnostic tables.

The historical output stem "figureE2" is retained for supplementary.tex.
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
    SENSITIVITY_CSV,
    configure_style,
    parse_output_args,
    read_csv,
    save_figure,
)


PREVIEW_DIR = FIGURE_DIR


def generate_sensitivity_figure(
    rows: list[dict[str, str]],
    *,
    output_dir: Path = FIGURE_DIR,
    preview_dir: Path = PREVIEW_DIR,
) -> None:
    by_scenario = {row["scenario"]: row for row in rows}
    expected = {
        "Baseline",
        "CONF floor 0.35",
        "CONF floor 0.45",
        "Functional floor 0.25",
        "Functional floor 0.35",
        "Mixed delta 0.05",
        "Mixed delta 0.10",
        "Minimum events 5",
        "Minimum events 10",
        "Maximum two memberships",
        "Persistence liberal",
        "Persistence conservative",
        "Joint liberal",
        "Joint conservative",
    }
    missing = sorted(expected.difference(by_scenario))
    if missing:
        raise ValueError(f"Missing sensitivity scenarios: {missing}")

    panel_a = [
        ("Baseline", "Baseline"),
        ("CONF floor 0.35", "CONF 0.35"),
        ("CONF floor 0.45", "CONF 0.45"),
        ("Functional floor 0.25", "Functional 0.25"),
        ("Functional floor 0.35", "Functional 0.35"),
        ("Minimum events 5", "Minimum events 5"),
        ("Minimum events 10", "Minimum events 10"),
        ("Joint liberal", "Joint liberal"),
        ("Joint conservative", "Joint conservative"),
    ]
    panel_b = [
        ("Baseline", "Baseline"),
        ("Mixed delta 0.05", "Mixed delta 0.05"),
        ("Mixed delta 0.10", "Mixed delta 0.10"),
        ("Maximum two memberships", "Maximum two"),
        ("Joint liberal", "Joint liberal"),
        ("Joint conservative", "Joint conservative"),
    ]
    panel_c = [
        ("Baseline", "Baseline"),
        ("CONF floor 0.35", "CONF 0.35"),
        ("CONF floor 0.45", "CONF 0.45"),
        ("Minimum events 5", "Minimum events 5"),
        ("Minimum events 10", "Minimum events 10"),
        ("Persistence liberal", "Persistence liberal"),
        ("Persistence conservative", "Persistence conservative"),
        ("Joint liberal", "Joint liberal"),
        ("Joint conservative", "Joint conservative"),
    ]

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(7.2, 8.0),
        gridspec_kw={"height_ratios": [1.18, 0.86, 1.18]},
    )

    # Panel A: eligibility and functional coverage.
    ax = axes[0]
    y = np.arange(len(panel_a))[::-1]
    formal = np.array([int(by_scenario[key]["formal_eligible"]) for key, _ in panel_a])
    functional = np.array(
        [int(by_scenario[key]["functionally_interpreted"]) for key, _ in panel_a]
    )
    ax.scatter(formal, y + 0.13, s=24, marker="o", color="#0072B2", label="Formal eligible")
    ax.scatter(
        functional,
        y - 0.13,
        s=24,
        marker="s",
        color="#E69F00",
        label="Functional interpretation",
    )
    for x_value, y_value in zip(formal, y + 0.13):
        ax.text(x_value + 35, y_value, f"{x_value:,}", va="center", fontsize=6.5)
    for x_value, y_value in zip(functional, y - 0.13):
        ax.text(x_value + 35, y_value, f"{x_value:,}", va="center", fontsize=6.5)
    ax.set_xlim(1900, 4600)
    ax.set_yticks(y, [label for _, label in panel_a])
    ax.set_xlabel("Developers")
    ax.set_title("Eligibility and functional coverage", loc="left", fontweight="bold")
    ax.legend(loc="lower right", frameon=False, ncol=2)

    # Panel B: breadth of mixed membership and case-level stability.
    ax = axes[1]
    y = np.arange(len(panel_b))[::-1]
    mixed = np.array([int(by_scenario[key]["mixed"]) for key, _ in panel_b])
    jaccard = np.array(
        [float(by_scenario[key]["mean_membership_jaccard"]) for key, _ in panel_b]
    )
    ax.scatter(mixed, y, s=27, marker="D", color="#009E73")
    for x_value, y_value, j_value in zip(mixed, y, jaccard):
        ax.text(
            x_value + 7,
            y_value,
            f"{x_value:,}  (J={j_value:.3f})",
            va="center",
            fontsize=6.5,
        )
    ax.set_xlim(140, 370)
    ax.set_yticks(y, [label for _, label in panel_b])
    ax.set_xlabel("Mixed functional interpretations (mean membership Jaccard in labels)")
    ax.set_title("Mixed-membership breadth and stability", loc="left", fontweight="bold")

    # Panel C: temporal reportability.
    ax = axes[2]
    y = np.arange(len(panel_c))[::-1]
    persistence = np.array(
        [int(by_scenario[key]["persistence_reportable"]) for key, _ in panel_c]
    )
    ax.scatter(persistence, y, s=27, marker="^", color="#CC79A7")
    for x_value, y_value in zip(persistence, y):
        ax.text(x_value + 30, y_value, f"{x_value:,}", va="center", fontsize=6.5)
    ax.set_xlim(1550, 3550)
    ax.set_yticks(y, [label for _, label in panel_c])
    ax.set_xlabel("Developers with reportable temporal persistence")
    ax.set_title("Temporal reportability", loc="left", fontweight="bold")

    for panel_index, ax in enumerate(axes):
        ax.grid(axis="x", color="#D9D9D9", linewidth=0.6, alpha=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.text(
            -0.13,
            1.02,
            chr(ord("A") + panel_index),
            transform=ax.transAxes,
            fontsize=10,
            fontweight="bold",
            va="bottom",
        )

    fig.subplots_adjust(left=0.27, right=0.98, bottom=0.07, top=0.97, hspace=0.52)
    save_figure(fig, "figureE2", output_dir=output_dir, preview_dir=preview_dir)



def main(argv: list[str] | None = None) -> None:
    args = parse_output_args(__doc__, PREVIEW_DIR, argv)
    configure_style()
    generate_sensitivity_figure(
        read_csv(SENSITIVITY_CSV),
        output_dir=args.output_dir,
        preview_dir=args.preview_dir,
    )
    print(f"Wrote {args.output_dir / 'figureE2.pdf'}")
    print(f"Wrote {args.preview_dir / 'figureE2.png'}")


if __name__ == "__main__":
    main()
