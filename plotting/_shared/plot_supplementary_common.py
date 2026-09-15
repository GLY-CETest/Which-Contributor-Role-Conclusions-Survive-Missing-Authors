"""Portable supplementary plotting paths; redraw supplied aggregate tables only."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
DIAGNOSTIC_DIR = ROOT / "expected" / "figures"
PROXY_CSV = DIAGNOSTIC_DIR / "PROXY_MODEL_PERFORMANCE.csv"
SENSITIVITY_CSV = DIAGNOSTIC_DIR / "THRESHOLD_SENSITIVITY_SUMMARY.csv"
FIGURE_DIR = ROOT / "outputs" / "figures"



def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def configure_style() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8.5,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.linewidth": 0.8,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.facecolor": "white",
        }
    )



def parse_output_args(
    description: str,
    default_preview_dir: Path,
    argv: list[str] | None = None,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=FIGURE_DIR,
        help="Destination for the manuscript PDF (default: outputs/figures/).",
    )
    parser.add_argument(
        "--preview-dir",
        type=Path,
        default=default_preview_dir,
        help="Destination for the 600-dpi PNG preview.",
    )
    return parser.parse_args(argv)


def save_figure(
    fig: mpl.figure.Figure,
    stem: str,
    *,
    output_dir: Path,
    preview_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(preview_dir / f"{stem}.png", dpi=600, bbox_inches="tight")
    plt.close(fig)
