"""Portable paths and unchanged manuscript plotting style.

These scripts redraw supplied numerical tables; they do not reconstruct source events.
"""
from __future__ import annotations
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
PLOT_ROOT = ROOT / "plotting"
FIGURE_DIR = ROOT / "outputs" / "figures"
DATA_DIR = ROOT / "expected" / "figures"
SHARED_DATA_DIR = DATA_DIR

PRIMARY_BLUE = "#0072B2"
LIGHT_BLUE = "#56B4E9"
MEDIUM_GRAY = "#7A7A7A"
LIGHT_GRAY = "#D9D9D9"
DARK_GRAY = "#3F3F3F"
BLACK = "#000000"
GRID_GRAY = "#E1E1E1"
FIGURE_WIDTH = 6.69

@dataclass(frozen=True)
class FigurePaths:
    output_dir: Path
    data_dir: Path
    preview_dir: Path
    shared_data_dir: Path

def figure_paths(number: int, *, output_dir: Path | None = None,
                 data_dir: Path | None = None, preview_dir: Path | None = None,
                 shared_data_dir: Path | None = None) -> FigurePaths:
    return FigurePaths(
        output_dir=(output_dir if output_dir is not None else FIGURE_DIR).resolve(),
        data_dir=(data_dir if data_dir is not None else FIGURE_DIR / "plotted_data").resolve(),
        preview_dir=(preview_dir if preview_dir is not None else FIGURE_DIR).resolve(),
        shared_data_dir=(shared_data_dir if shared_data_dir is not None else DATA_DIR).resolve(),
    )

def parse_figure_paths(number: int) -> FigurePaths:
    parser = argparse.ArgumentParser(description=f"Redraw Figure {number} from supplied plot data.")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--preview-dir", type=Path)
    parser.add_argument("--shared-data-dir", type=Path)
    return figure_paths(number, **vars(parser.parse_args()))

def configure_style() -> None:
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8.0, "axes.labelsize": 8.5, "axes.titlesize": 9.0,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.2,
        "axes.linewidth": 0.65, "lines.linewidth": 1.0, "patch.linewidth": 0.55,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 3.0, "ytick.major.size": 3.0,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white",
        "figure.facecolor": "white", "axes.facecolor": "white",
    })

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def save_figure(fig: mpl.figure.Figure, stem: str, paths: FigurePaths) -> None:
    paths.output_dir.mkdir(parents=True, exist_ok=True)
    paths.preview_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(paths.output_dir / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(paths.preview_dir / f"{stem}.png", dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def clean_axis(ax: mpl.axes.Axes, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID_GRAY, linewidth=0.55)
    ax.set_axisbelow(True)

