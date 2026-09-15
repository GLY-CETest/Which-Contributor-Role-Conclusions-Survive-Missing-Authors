"""Redraw Figure 7 from supplied plot data (not raw-source reconstruction)."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Allow direct execution from any working directory.
PLOT_ROOT = Path(__file__).resolve().parents[1]
if str(PLOT_ROOT) not in sys.path:
    sys.path.insert(0, str(PLOT_ROOT))

from _shared.plot_common import (
    BLACK,
    DARK_GRAY,
    DATA_DIR,
    FIGURE_WIDTH,
    LIGHT_BLUE,
    LIGHT_GRAY,
    MEDIUM_GRAY,
    PRIMARY_BLUE,
    FigurePaths,
    clean_axis,
    configure_style,
    figure_paths,
    parse_figure_paths,
    read_csv,
    save_figure,
    write_csv,
)


def build_figure7(paths: FigurePaths | None = None) -> None:
    paths = paths if paths is not None else figure_paths(7)
    plot_rows = read_csv(DATA_DIR / "figure7_validation_metrics.csv")
    blinded_lookup = {
        ("gate" if row["panel"] == "A" else "system-human", row["reviewer"], row["metric"]): row
        for row in plot_rows if row["panel"] in {"A", "B"}
    }
    secondary_keys = {
        "Inter-reviewer primary": ("Phase 1 inter-rater", "Primary exact agreement"),
        "Inter-reviewer Jaccard": ("Phase 1 inter-rater", "Mean set Jaccard"),
        "Phase 2 overall support": (
            "Phase 2 joint support",
            "Both reviewers at least partially support Overall interpretation support",
        ),
    }
    final_lookup = {
        secondary_keys[row["metric"]]: row for row in plot_rows if row["panel"] == "C"
    }

    source_rows: list[dict[str, object]] = []
    for panel, reviewer, metric in [
        ("A", "A", "Qualified above gate"),
        ("A", "B", "Qualified above gate"),
        ("A", "A", "Qualified below gate"),
        ("A", "B", "Qualified below gate"),
        ("B", "A", "Exact function-set match"),
        ("B", "B", "Exact function-set match"),
        ("B", "A", "Any overlap or joint stopping state"),
        ("B", "B", "Any overlap or joint stopping state"),
        ("B", "A", "System-set containment among functional outputs"),
        ("B", "B", "System-set containment among functional outputs"),
        ("B", "A", "Micro precision"),
        ("B", "B", "Micro precision"),
        ("B", "A", "Micro recall"),
        ("B", "B", "Micro recall"),
    ]:
        group = "gate" if panel == "A" else "system-human"
        row = blinded_lookup[(group, reviewer, metric)]
        source_rows.append(
            {
                "panel": panel,
                "reviewer": reviewer,
                "metric": metric,
                "estimate": float(row["estimate"]),
                "ci_low": float(row["ci_low"]),
                "ci_high": float(row["ci_high"]),
                "n": int(row["n"]),
            }
        )

    secondary_specs = [
        (
            "Inter-reviewer primary",
            "Phase 1 inter-rater",
            "Primary exact agreement",
        ),
        (
            "Inter-reviewer Jaccard",
            "Phase 1 inter-rater",
            "Mean set Jaccard",
        ),
        (
            "Phase 2 overall support",
            "Phase 2 joint support",
            "Both reviewers at least partially support Overall interpretation support",
        ),
    ]
    for label, component, metric in secondary_specs:
        row = final_lookup[(component, metric)]
        source_rows.append(
            {
                "panel": "C",
                "reviewer": "Joint",
                "metric": label,
                "estimate": float(row["estimate"]),
                "ci_low": float(row["ci_low"]),
                "ci_high": float(row["ci_high"]),
                "n": int(row["n"]),
            }
        )

    write_csv(
        paths.data_dir / "figure7_validation_metrics.csv",
        source_rows,
        ["panel", "reviewer", "metric", "estimate", "ci_low", "ci_high", "n"],
    )

    # Keep the blinded system--reviewer comparison visually primary.  Stacking
    # the two shorter panels leaves substantially more horizontal plotting space
    # than three side-by-side panels with long metric labels.
    # Keep the two-plus-one layout compact enough for surrounding results text
    # at manuscript width; point and label sizes are unchanged.
    fig = plt.figure(figsize=(FIGURE_WIDTH, 3.65))
    axes = [
        fig.add_axes((0.185, 0.645, 0.290, 0.220)),
        fig.add_axes((0.690, 0.175, 0.290, 0.690)),
        fig.add_axes((0.185, 0.175, 0.290, 0.270)),
    ]
    fig.text(
        0.015, 0.910, "A  Phase 1 evidence sufficiency",
        fontsize=9.0, fontweight="bold", va="bottom",
    )
    fig.text(
        0.530, 0.910, "B  Phase 1 system–reviewer",
        fontsize=9.0, fontweight="bold", va="bottom",
    )
    fig.text(
        0.015, 0.485, "C  Review diagnostics",
        fontsize=9.0, fontweight="bold", va="bottom",
    )
    reviewer_style = {
        "A": (PRIMARY_BLUE, "o", -0.10),
        "B": (MEDIUM_GRAY, "s", 0.10),
    }

    gate_labels = ["Passed gates\n(n = 64)", "Failed general gate\n(n = 8)"]
    gate_metrics = ["Qualified above gate", "Qualified below gate"]
    y = np.arange(len(gate_labels))
    for reviewer, (color, marker, offset) in reviewer_style.items():
        for ypos, metric in zip(y, gate_metrics):
            row = blinded_lookup[("gate", reviewer, metric)]
            estimate = 100 * float(row["estimate"])
            lo = 100 * float(row["ci_low"])
            hi = 100 * float(row["ci_high"])
            axes[0].errorbar(
                estimate,
                ypos + offset,
                xerr=np.array([[estimate - lo], [hi - estimate]]),
                fmt=marker,
                color=color,
                ecolor=color,
                markersize=4.0,
                elinewidth=0.9,
                capsize=2.0,
                label=f"Reviewer {reviewer}" if ypos == 0 else None,
            )
    axes[0].set_yticks(y, gate_labels)
    axes[0].set_ylim(1.45, -0.45)
    axes[0].set_xlabel("Sufficient or partially\nsufficient (%)", fontsize=8.0)

    system_labels = [
        "Exact B–F set",
        "Nonempty overlap /\nboth empty",
        "Containment\n(n = 50)",
        "Micro-precision",
        "Micro-recall",
    ]
    system_metrics = [
        "Exact function-set match",
        # Retain the frozen data key for the displayed nonempty-overlap/both-empty metric.
        "Any overlap or joint stopping state",
        "System-set containment among functional outputs",
        "Micro precision",
        "Micro recall",
    ]
    y = np.arange(len(system_labels))
    for reviewer, (color, marker, offset) in reviewer_style.items():
        for ypos, metric in zip(y, system_metrics):
            row = blinded_lookup[("system-human", reviewer, metric)]
            estimate = 100 * float(row["estimate"])
            lo = 100 * float(row["ci_low"])
            hi = 100 * float(row["ci_high"])
            axes[1].errorbar(
                estimate,
                ypos + offset,
                xerr=np.array([[estimate - lo], [hi - estimate]]),
                fmt=marker,
                color=color,
                ecolor=color,
                markersize=4.0,
                elinewidth=0.9,
                capsize=2.0,
            )
    axes[1].set_yticks(y, system_labels)
    axes[1].set_ylim(4.55, -0.55)
    axes[1].set_xlabel("Correspondence (%)", fontsize=8.0)

    secondary_labels = [
        "Phase 1: primary\ninter-reviewer agreement",
        "Phase 1: mean\ninter-reviewer Jaccard",
        "Phase 2: revealed\noutput support",
    ]
    y = np.arange(len(secondary_labels))
    for ypos, (label, component, metric) in zip(y, secondary_specs):
        row = final_lookup[(component, metric)]
        estimate = 100 * float(row["estimate"])
        lo = 100 * float(row["ci_low"])
        hi = 100 * float(row["ci_high"])
        color = LIGHT_BLUE if "Phase 2" not in label else LIGHT_GRAY
        edge = PRIMARY_BLUE if "Phase 2" not in label else MEDIUM_GRAY
        axes[2].errorbar(
            estimate,
            ypos,
            xerr=np.array([[estimate - lo], [hi - estimate]]),
            fmt="D" if "Phase 2" not in label else "s",
            markerfacecolor=color,
            markeredgecolor=edge,
            color=edge,
            ecolor=edge,
            markersize=4.2,
            elinewidth=0.9,
            capsize=2.0,
        )
    axes[2].set_yticks(y, secondary_labels)
    axes[2].set_ylim(2.50, -0.50)
    axes[2].axhline(1.5, color=LIGHT_GRAY, linewidth=0.65, linestyle="--")
    axes[2].set_xlabel("Agreement / support (%)", fontsize=8.0)

    for ax in axes:
        ax.set_xlim(0, 104)
        ax.set_xticks([0, 25, 50, 75, 100])
        clean_axis(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper right",
        bbox_to_anchor=(0.985, 1.005),
        ncol=2,
        frameon=False,
        handletextpad=0.4,
        columnspacing=1.2,
    )
    fig.text(
        0.015, 0.030,
        "Points and lines: estimates and 95% CIs. Phase 2 support is a secondary diagnostic.",
        fontsize=7.2, color=DARK_GRAY,
    )
    save_figure(fig, "figure7_ipm", paths)


def main() -> None:
    paths = parse_figure_paths(7)
    configure_style()
    build_figure7(paths=paths)
    print(f"Rebuilt Figure 7: {paths.output_dir / 'figure7_ipm.pdf'}")


if __name__ == "__main__":
    main()
