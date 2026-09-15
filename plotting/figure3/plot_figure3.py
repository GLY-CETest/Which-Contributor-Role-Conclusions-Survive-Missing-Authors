"""Redraw Figure 3 from supplied plot data (not raw-source reconstruction)."""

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


def build_figure3(paths: FigurePaths | None = None) -> None:
    paths = paths if paths is not None else figure_paths(3)
    counts = {row["stage"]: int(row["count"]) for row in read_csv(DATA_DIR / "figure3_evidence_qualification.csv")}
    total = counts["Canonical developers with attributed events"]
    human = counts["Human developers"]
    general = counts["General evidence qualified"]
    formal = counts["Evidence-condition qualified"]
    interpreted = counts["Functionally interpreted"]
    unclassified = counts["Functionally unclassified"]
    insufficient = counts["Insufficient evidence"]
    bots = counts["Automation/bot actor"]

    expected = (13501, 13470, 4389, 4345, 2423, 1922, 9125, 31)
    observed = (total, human, general, formal, interpreted, unclassified, insufficient, bots)
    if observed != expected:
        raise ValueError(f"Figure 3 counts changed: expected {expected}, observed {observed}")

    source_rows = [
        {"stage": "Canonical developers with attributed events", "count": total, "share_of_attributed": total / total},
        {"stage": "Human developers", "count": human, "share_of_attributed": human / total},
        {"stage": "General evidence qualified", "count": general, "share_of_attributed": general / total},
        {"stage": "Evidence-condition qualified", "count": formal, "share_of_attributed": formal / total},
        {"stage": "Functionally interpreted", "count": interpreted, "share_of_attributed": interpreted / total},
        {"stage": "Functionally unclassified", "count": unclassified, "share_of_attributed": unclassified / total},
        {"stage": "Insufficient evidence", "count": insufficient, "share_of_attributed": insufficient / total},
        {"stage": "Automation/bot actor", "count": bots, "share_of_attributed": bots / total},
    ]
    write_csv(
        paths.data_dir / "figure3_evidence_qualification.csv",
        source_rows,
        ["stage", "count", "share_of_attributed"],
    )

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, 3.00), constrained_layout=True)
    y = np.arange(5)
    stage_labels = [
        "Canonical developers\nwith attributed events",
        "Human developers",
        "General evidence qualified",
        "Evidence-condition qualified",
        "Evidence-qualified outcomes",
    ]
    stage_counts = [total, human, general, formal]
    ax.barh(y[:4], stage_counts, height=0.58, color=PRIMARY_BLUE, edgecolor="none")
    ax.barh(y[4], interpreted, height=0.58, color=PRIMARY_BLUE, edgecolor="none")
    ax.barh(
        y[4],
        unclassified,
        left=interpreted,
        height=0.58,
        color=MEDIUM_GRAY,
        edgecolor="none",
    )

    for ypos, count in zip(y[:4], stage_counts):
        ax.text(
            count + 180,
            ypos,
            f"{count:,} ({count / total:.1%})",
            va="center",
            ha="left",
            fontsize=7.5,
            color=DARK_GRAY,
        )

    ax.text(
        interpreted / 2,
        y[4],
        f"Interpreted\n{interpreted:,} ({interpreted / total:.1%})",
        va="center",
        ha="center",
        fontsize=7.0,
        color="white",
        linespacing=1.05,
    )
    ax.text(
        interpreted + unclassified / 2,
        y[4],
        f"Unclassified\n{unclassified:,} ({unclassified / total:.1%})",
        va="center",
        ha="center",
        fontsize=7.0,
        color="white",
        linespacing=1.05,
    )

    ax.set_yticks(y, stage_labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 15100)
    ax.set_xlabel(f"Canonical developers (denominator: {total:,})")
    ax.set_xticks(np.arange(0, 15001, 2500))
    clean_axis(ax)
    save_figure(fig, "figure3_ipm", paths)


def main() -> None:
    paths = parse_figure_paths(3)
    configure_style()
    build_figure3(paths=paths)
    print(f"Rebuilt Figure 3: {paths.output_dir / 'figure3_ipm.pdf'}")


if __name__ == "__main__":
    main()
