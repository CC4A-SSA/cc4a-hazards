"""Draw the station offsets of the temperature source on a map.

Usage::

    uv run --with matplotlib python scripts/plot_tmax_offsets.py OFFSETS.csv MAP.png

``OFFSETS.csv`` is a station table: what ``scripts/combine_tmax_offsets.py`` writes with
every station once, or the table of one of the station checks. Each station that was
used is one mark at its position. The colour is the bias, source minus station,
in classes one degree wide: grey within one degree, blue where the source is cooler, red
where it is warmer. The shape says the same, so the map does not rest on colour alone: a
triangle pointing up where the source is warmer, pointing down where it is cooler, a dot
within one degree. There is no base map: the marks themselves show where the stations
are, which is also where the answer is known.

matplotlib is not a dependency of the package, so it is asked for on the command line.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

SURFACE = "#fcfcfb"
INK, MUTED = "#1f1f1e", "#6b6b68"
# Two hues with a neutral middle: blue where the source is cooler, red where warmer.
CLASSES = (
    (-99.0, -3.0, "#174a8c", "v", "cooler by more than 3"),
    (-3.0, -2.0, "#3f84c8", "v", "cooler by 2 to 3"),
    (-2.0, -1.0, "#7db4e6", "v", "cooler by 1 to 2"),
    (-1.0, 1.0, "#b3b2ad", "o", "within 1"),
    (1.0, 2.0, "#f08f80", "^", "warmer by 1 to 2"),
    (2.0, 3.0, "#d4543f", "^", "warmer by 2 to 3"),
    (3.0, 99.0, "#9c1f1b", "^", "warmer by more than 3"),
)


def main(argv: list[str]) -> int:
    """Draw the map."""
    with Path(argv[1]).open(encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle) if row["used"] == "True"]
    fig, ax = plt.subplots(figsize=(8.2, 8.6), dpi=150, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    handles = []
    for low, high, colour, marker, label in CLASSES:
        group = [r for r in rows if low < float(r["bias"]) <= high]
        ax.scatter(
            [float(r["lon"]) for r in group],
            [float(r["lat"]) for r in group],
            s=30 if marker == "o" else 46,
            marker=marker,
            color=colour,
            edgecolors=SURFACE,
            linewidths=0.9,
            zorder=3,
        )
        handles.append(
            Line2D(
                [],
                [],
                marker=marker,
                linestyle="",
                markersize=8,
                markerfacecolor=colour,
                markeredgecolor=SURFACE,
                label=f"{label}  ({len(group)})",
            )
        )
    ax.set_aspect("equal")
    ax.set_xlim(-20, 53)
    ax.set_ylim(-36, 22)
    ax.grid(color="#e6e5e1", linewidth=0.6, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xlabel("Longitude", color=MUTED, fontsize=9)
    ax.set_ylabel("Latitude", color=MUTED, fontsize=9)
    ax.set_title(
        "Maximum temperature: source minus weather station",
        loc="left",
        color=INK,
        fontsize=13,
        fontweight="bold",
        pad=24,
    )
    ax.text(
        0,
        1.02,
        f"CHIRTS-ERA5 against {len(rows)} stations, mean difference, degC",
        transform=ax.transAxes,
        color=MUTED,
        fontsize=9.5,
    )
    legend = ax.legend(
        handles=handles,
        loc="lower left",
        frameon=False,
        fontsize=8.5,
        labelcolor=INK,
        title="Source is… (stations)",
        title_fontsize=9,
    )
    legend.get_title().set_color(MUTED)
    legend.set_alignment("left")
    fig.tight_layout()
    fig.savefig(argv[2], facecolor=SURFACE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
