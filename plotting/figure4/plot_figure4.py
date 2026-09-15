"""Redraw Figure 4 from supplied plot data (not raw-source reconstruction)."""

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


def build_figure4(paths: FigurePaths | None = None) -> None:
    paths = paths if paths is not None else figure_paths(4)
    rows = read_csv(DATA_DIR / "figure4_a_primary_migration.csv")
    migration = {
        row["destination"]: int(row["count"])
        for row in rows
    }
    total = sum(migration.values())
    if total != 2038:
        raise ValueError(f"Figure 4 A-primary total changed: {total}")

    order = ["B", "C", "D", "E", "F", "UNCLASSIFIED"]
    expected = (689, 185, 315, 22, 38, 789)
    if tuple(migration[key] for key in order) != expected:
        raise ValueError("Figure 4 migration counts differ from the frozen manuscript")
    labels = {
        "B": "B: Issue response",
        "C": "C: Procedural gatekeeping",
        "D": "D: Delivery closure",
        "E": "E: Institutional maintenance",
        "F": "F: Ecosystem bridging",
        "UNCLASSIFIED": "Functionally unclassified",
    }
    source_rows = [
        {
            "destination": key,
            "display_label": labels[key],
            "count": migration[key],
            "share_of_a_primary": migration[key] / total,
        }
        for key in order
    ]
    write_csv(
        paths.data_dir / "figure4_a_primary_migration.csv",
        source_rows,
        ["destination", "display_label", "count", "share_of_a_primary"],
    )

    # Match the manuscript's 0.76-linewidth placement so its labels retain
    # their intended print size instead of shrinking a full-width artwork.
    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH * 0.76, 2.30), constrained_layout=True)
    y = np.arange(len(order))
    values = [migration[key] for key in order]
    colors = [PRIMARY_BLUE] * 5 + [MEDIUM_GRAY]
    ax.barh(y, values, height=0.58, color=colors, edgecolor="none")
    for ypos, value in zip(y, values):
        ax.text(
            value + 14,
            ypos,
            f"{value:,} ({value / total:.1%})",
            va="center",
            ha="left",
            fontsize=7.5,
            color=DARK_GRAY,
        )
    ax.set_yticks(y, [labels[key] for key in order])
    ax.invert_yaxis()
    ax.set_xlim(0, 930)
    ax.set_xlabel(f"Initially A-primary developers (n = {total:,})")
    clean_axis(ax)
    save_figure(fig, "figure4_ipm", paths)


def main() -> None:
    paths = parse_figure_paths(4)
    configure_style()
    build_figure4(paths=paths)
    print(f"Rebuilt Figure 4: {paths.output_dir / 'figure4_ipm.pdf'}")


if __name__ == "__main__":
    main()
