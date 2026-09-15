"""Redraw Figure 5 from supplied plot data (not raw-source reconstruction)."""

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


def build_figure5(paths: FigurePaths | None = None) -> None:
    paths = paths if paths is not None else figure_paths(5)
    rows = read_csv(DATA_DIR / "figure5_architecture_comparison.csv")
    architectures = ["Initial A-F", "Revised B-F + Persistence"]
    statuses = ["single", "mixed", "unclassified"]
    display_architecture = {
        "Initial A-F": "Initial A–F",
        "Revised B-F + Persistence": "Revised B–F + persistence",
    }
    display_status = {
        "single": "Single",
        "mixed": "Mixed",
        "unclassified": "Functionally unclassified",
    }
    lookup = {
        (row["architecture"], row["status"]): {
            "n": int(row["count"]),
            "share": float(row["share_of_attributed"]),
        }
        for row in rows
    }
    qualified_totals = {
        architecture: sum(lookup[(architecture, status)]["n"] for status in statuses)
        for architecture in architectures
    }
    if set(qualified_totals.values()) != {4345}:
        raise ValueError(
            "Figure 5 formally qualified denominator changed: "
            f"expected 4,345 under both architectures, observed {qualified_totals}"
        )
    source_rows: list[dict[str, object]] = []
    for architecture in architectures:
        for status in statuses:
            item = lookup[(architecture, status)]
            source_rows.append(
                {
                    "architecture": architecture,
                    "status": status,
                    "count": item["n"],
                    "share_of_attributed": item["share"],
                    "share_of_formally_qualified": (
                        item["n"] / qualified_totals[architecture]
                    ),
                }
            )
    write_csv(
        paths.data_dir / "figure5_architecture_comparison.csv",
        source_rows,
        [
            "architecture",
            "status",
            "count",
            "share_of_attributed",
            "share_of_formally_qualified",
        ],
    )

    colors = [PRIMARY_BLUE, LIGHT_BLUE, MEDIUM_GRAY]
    hatches = ["", "...", "///"]
    # Match the 0.86-linewidth manuscript placement without shrinking fonts.
    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH * 0.86, 2.02), constrained_layout=True)
    y_positions = [1, 0]
    for ypos, architecture in zip(y_positions, architectures):
        left = 0.0
        for status, color, hatch in zip(statuses, colors, hatches):
            item = lookup[(architecture, status)]
            qualified_share = item["n"] / qualified_totals[architecture]
            width = 100.0 * qualified_share
            ax.barh(
                ypos,
                width,
                left=left,
                height=0.55,
                color=color,
                hatch=hatch,
                edgecolor="white",
                linewidth=0.55,
                label=display_status[status] if ypos == y_positions[0] else None,
            )
            text_color = "white" if status in {"single", "unclassified"} else DARK_GRAY
            ax.text(
                left + width / 2,
                ypos,
                f"{item['n']:,}\n{qualified_share:.1%}",
                ha="center",
                va="center",
                fontsize=7.0,
                color=text_color,
                linespacing=1.0,
                # Keep hatch strokes from obscuring the exact segment values.
                bbox={"facecolor": color, "edgecolor": "none", "pad": 0.5},
            )
            left += width

    ax.set_yticks(y_positions, [display_architecture[item] for item in architectures])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Qualified developers (%, n = 4,345 per architecture)")
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=3,
        frameon=False,
        handlelength=1.8,
        columnspacing=1.4,
    )
    clean_axis(ax)
    save_figure(fig, "figure5_ipm", paths)


def main() -> None:
    paths = parse_figure_paths(5)
    configure_style()
    build_figure5(paths=paths)
    print(f"Rebuilt Figure 5: {paths.output_dir / 'figure5_ipm.pdf'}")


if __name__ == "__main__":
    main()
