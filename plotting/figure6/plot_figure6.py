"""Redraw Figure 6 from supplied plot data (not raw-source reconstruction)."""

from __future__ import annotations

import sys
from collections import defaultdict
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


def build_figure6(paths: FigurePaths | None = None) -> None:
    paths = paths if paths is not None else figure_paths(6)
    summary = read_csv(DATA_DIR / "figure6_function_time_summary.csv")
    order = ["B", "C", "D", "E", "F", "UNCLASSIFIED"]
    labels = {
        "B": "B: Issue response",
        "C": "C: Procedural gatekeeping",
        "D": "D: Delivery closure",
        "E": "E: Institutional maintenance",
        "F": "F: Ecosystem bridging",
        "UNCLASSIFIED": "Functionally unclassified",
    }
    summary_lookup = {row["group"]: row for row in summary}
    distributions: dict[str, list[float]] = defaultdict(list)
    for row in read_csv(DATA_DIR / "figure6_persistence_values.csv"):
        distributions[row["group"]].append(float(row["persistence_score"]))
    if sum(len(distributions[group]) for group in order) != 2476:
        raise ValueError("Figure 6 reportable-case count no longer equals 2,476")

    source_rows: list[dict[str, object]] = []
    for group in order:
        row = summary_lookup[group]
        source_rows.append(
            {
                "group": group,
                "display_label": labels[group],
                "n": int(row["n"]),
                "persistence_reportable_n": int(row["persistence_reportable_n"]),
                "persistence_reportable_rate": float(row["persistence_reportable_rate"]),
                "reportability_ci_low": float(row["reportability_ci_low"]),
                "reportability_ci_high": float(row["reportability_ci_high"]),
            }
        )
    write_csv(
        paths.data_dir / "figure6_function_time_summary.csv",
        source_rows,
        [
            "group",
            "display_label",
            "n",
            "persistence_reportable_n",
            "persistence_reportable_rate",
            "reportability_ci_low",
            "reportability_ci_high",
        ],
    )
    value_rows = [
        {"group": group, "persistence_score": f"{value:.15g}"}
        for group in order
        for value in distributions[group]
    ]
    write_csv(
        paths.data_dir / "figure6_persistence_values.csv",
        value_rows,
        ["group", "persistence_score"],
    )

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(FIGURE_WIDTH, 3.65),
        sharey=True,
        gridspec_kw={"width_ratios": [1.05, 1.0]},
        constrained_layout=True,
    )
    y = np.arange(len(order))
    for ypos, group in zip(y, order):
        row = summary_lookup[group]
        rate = 100.0 * float(row["persistence_reportable_rate"])
        lo = 100.0 * float(row["reportability_ci_low"])
        hi = 100.0 * float(row["reportability_ci_high"])
        color = MEDIUM_GRAY if group == "UNCLASSIFIED" else PRIMARY_BLUE
        ax_a.errorbar(
            rate,
            ypos,
            xerr=np.array([[rate - lo], [hi - rate]]),
            fmt="o",
            color=color,
            ecolor=color,
            markersize=4.1,
            elinewidth=1.0,
            capsize=2.3,
            capthick=0.8,
        )
        ax_a.text(
            min(hi + 1.5, 101.5),
            ypos,
            f"{int(row['persistence_reportable_n']):,}/{int(row['n']):,}",
            va="center",
            ha="left",
            fontsize=6.9,
            color=DARK_GRAY,
        )

    box_data = [distributions[group] for group in order]
    box = ax_b.boxplot(
        box_data,
        positions=y,
        widths=0.52,
        orientation="horizontal",
        patch_artist=True,
        showfliers=True,
        medianprops={"color": BLACK, "linewidth": 1.0},
        boxprops={"linewidth": 0.7, "edgecolor": DARK_GRAY},
        whiskerprops={"linewidth": 0.7, "color": DARK_GRAY},
        capprops={"linewidth": 0.7, "color": DARK_GRAY},
        flierprops={
            "marker": "o",
            "markersize": 1.6,
            "markerfacecolor": MEDIUM_GRAY,
            "markeredgecolor": "none",
            "alpha": 0.55,
        },
    )
    for patch, group in zip(box["boxes"], order):
        patch.set_facecolor(MEDIUM_GRAY if group == "UNCLASSIFIED" else LIGHT_BLUE)
        patch.set_alpha(0.9)

    ax_a.set_yticks(y, [labels[group] for group in order])
    ax_a.set_ylim(-0.65, len(order) - 0.35)
    ax_a.invert_yaxis()
    ax_a.set_xlim(30, 106)
    ax_a.set_xlabel("Persistence reportability (%, 95% CI)")
    ax_a.set_xticks([40, 60, 80, 100])
    clean_axis(ax_a)

    ax_b.tick_params(axis="y", labelleft=False)
    ax_b.set_xlim(0.70, 1.005)
    ax_b.set_xticks([0.70, 0.80, 0.90, 1.00])
    ax_b.set_xlabel("PersistenceScore (reportable developers)")
    clean_axis(ax_b)

    ax_a.set_title("A  Temporal reportability", loc="left", fontweight="bold")
    ax_b.set_title("B  Reportable persistence", loc="left", fontweight="bold")
    save_figure(fig, "figure6_ipm", paths)


def main() -> None:
    paths = parse_figure_paths(6)
    configure_style()
    build_figure6(paths=paths)
    print(f"Rebuilt Figure 6: {paths.output_dir / 'figure6_ipm.pdf'}")


if __name__ == "__main__":
    main()
