r"""Map the output of the ``tmax-offset`` stage for a run.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with matplotlib python scripts/offset_map.py \
        RUN_FILE STATIONS.csv OUT.png

Draws the estimated offset of the temperature source (decision 0010) and the
standard error of each cell's correction side by side, with the stations of
``STATIONS.csv`` (the table the stage was fitted on) as rings. Run the
``tmax-offset`` stage first.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import zarr
from matplotlib.colors import BoundaryNorm, ListedColormap
from numpy.typing import NDArray

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.tmax_offset import STORE

SURFACE, INK, MUTED = "#fcfcfb", "#1f1f1e", "#6b6b68"
OFFSET_STEPS = (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0)
OFFSET_COLOURS = ("#174a8c", "#3f84c8", "#7db4e6", "#d9d8d3", "#f08f80", "#d4543f", "#9c1f1b")
SE_STEPS = (0.2, 0.3, 0.4, 0.5)
SE_COLOURS = ("#f2efe8", "#d9cfbd", "#b3a07f", "#806a45", "#4d3d22")

Array = NDArray[np.float64]


def draw(
    lats: Array, lons: Array, offset: Array, se: Array, stations: list[dict[str, str]], out: Path
) -> None:
    """Draw the offset and its standard error side by side."""
    mpl.rcParams.update({"font.size": 8, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(11, 6.2), dpi=150, facecolor=SURFACE)
    extent = (lons[0] - 0.025, lons[-1] + 0.025, lats[-1] - 0.025, lats[0] + 0.025)
    layers = (
        (offset, OFFSET_STEPS, OFFSET_COLOURS, "Estimated offset, source less stations (degC)"),
        (se, SE_STEPS, SE_COLOURS, "Standard error of the cell's correction (degC)"),
    )
    lat_lo, lat_hi, lon_lo, lon_hi = extent[2], extent[3], extent[0], extent[1]
    near = [
        r
        for r in stations
        if lat_lo <= float(r["lat"]) <= lat_hi and lon_lo <= float(r["lon"]) <= lon_hi
    ]
    for ax, (values, steps, colours, title) in zip(axes, layers, strict=True):
        ax.set_facecolor(SURFACE)
        bounds = [-99.0, *steps, 99.0]
        image = ax.imshow(
            values,
            extent=extent,
            cmap=ListedColormap(colours),
            norm=BoundaryNorm(bounds, len(colours)),
            interpolation="nearest",
        )
        ax.scatter(
            [float(r["lon"]) for r in near],
            [float(r["lat"]) for r in near],
            s=18,
            c="none",
            edgecolors=INK,
            linewidths=0.8,
            zorder=3,
        )
        ax.set_title(title, loc="left", color=INK, fontsize=9)
        ax.tick_params(colors=MUTED, labelsize=7, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
        bar = fig.colorbar(image, ax=ax, orientation="horizontal", fraction=0.05, pad=0.06)
        bar.set_ticks(list(steps))
        bar.ax.tick_params(colors=MUTED, labelsize=7, length=0)
        bar.outline.set_visible(False)
    fig.text(
        0.01,
        0.01,
        f"Rings: the {len(near)} stations in the box. Fitted on all stations of the "
        "station checks. Decision 0010.",
        color=MUTED,
        fontsize=7,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out, facecolor=SURFACE)


def main(argv: list[str]) -> int:
    """Read the stage output and draw it."""
    cfg = load_run(Path(argv[1]))
    directory = output_dir(cfg, get_stage("tmax-offset"))
    if not is_complete(directory):
        print(f"run the tmax-offset stage first: {directory} is not built", file=sys.stderr)
        return 3
    group = zarr.open_group(directory / STORE, mode="r")
    lats = np.asarray(store.array_of(group, "lat")[:])
    lons = np.asarray(store.array_of(group, "lon")[:])
    offset = np.asarray(store.array_of(group, "offset")[:], dtype=np.float64)
    se = np.asarray(store.array_of(group, "se")[:], dtype=np.float64)
    with Path(argv[2]).open(encoding="utf-8") as handle:
        stations = list(csv.DictReader(handle))
    draw(lats, lons, offset, se, stations, Path(argv[3]))
    print(
        f"offset median {np.nanmedian(offset):+.2f}, 5th to 95th percentile "
        f"{np.nanpercentile(offset, 5):+.2f} to {np.nanpercentile(offset, 95):+.2f}; "
        f"standard error {np.nanmin(se):.2f} to {np.nanmax(se):.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
