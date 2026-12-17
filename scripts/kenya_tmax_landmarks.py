"""Check the level and the placement of maximum temperature at known places in Kenya.

Usage::

    uv run python scripts/kenya_tmax_landmarks.py runs/kenya.yaml

Reads the ``dekads.zarr`` of the run and takes the mean daily maximum temperature of its
last ten years. It prints:

- the coldest cell of the box, and how far it is from the summit of Mount Kenya;
- the coldest cell around Kilimanjaro, and how far it is from Kibo;
- the mean maximum along two lines across the coast, at the latitudes of Mombasa and
  Malindi, from inland to the sea;
- the mean maximum in the middle of Lake Victoria.

The first two test that the grid is in the right place: a cube shifted by a few cells
would put its coldest cell off the summits. All four show the level the cube gives to
places whose climate is well known.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import zarr

from cc4a_hazards.config import load_run
from cc4a_hazards.dekad_cube import STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.store import array_of

YEARS = 10
MOUNT_KENYA = (-0.15, 37.31)
KIBO = (-3.07, 37.35)


def main(argv: list[str]) -> int:
    """Print the checks."""
    cfg = load_run(Path(argv[1]))
    directory = output_dir(cfg, get_stage("dekads"))
    if not is_complete(directory):
        print(f"run 'cc4a-hazards dekads {argv[1]}' first", file=sys.stderr)
        return 1
    group = zarr.open_group(directory / STORE, mode="r")
    lat = np.asarray(array_of(group, "lat")[:])
    lon = np.asarray(array_of(group, "lon")[:])
    steps = slice(-YEARS * DEKADS_PER_YEAR, None)
    days = np.asarray(array_of(group, "tmax_valid_days")[steps]).astype(np.float64)
    total = np.asarray(array_of(group, "tmax_sum")[steps]).astype(np.float64)
    total[days == 0] = 0
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = total.sum(axis=0) / days.sum(axis=0) / 10

    def coldest(place: tuple[float, float], reach: float, name: str) -> None:
        near = (abs(lat[:, None] - place[0]) < reach) & (abs(lon[None, :] - place[1]) < reach)
        row, col = np.unravel_index(np.nanargmin(np.where(near, mean, np.nan)), mean.shape)
        off = max(abs(lat[row] - place[0]), abs(lon[col] - place[1])) / cfg.resolution_deg
        print(
            f"coldest cell near {name}: {mean[row, col]:.1f} degC at {lat[row]:.3f}, "
            f"{lon[col]:.3f}, {off:.1f} cell(s) from the summit at {place[0]}, {place[1]}"
        )

    def across(latitude: float, west: float, east: float, name: str) -> None:
        row = int(np.argmin(abs(lat - latitude)))
        cells = [
            "sea" if np.isnan(mean[row, col]) else f"{mean[row, col]:.1f}"
            for col in np.flatnonzero((lon > west) & (lon < east))
        ]
        print(f"{name}, {latitude}, from {west} E to {east} E: " + " ".join(cells))

    print(f"{cfg.name}: mean daily maximum, last {YEARS} years of the run")
    coldest(MOUNT_KENYA, 1.0, "Mount Kenya")
    coldest(KIBO, 0.6, "Kilimanjaro")
    across(-4.05, 39.2, 39.8, "Mombasa latitude")
    across(-3.23, 39.6, 40.3, "Malindi latitude")
    row, col = int(np.argmin(abs(lat + 1.0))), int(np.argmin(abs(lon - 33.6)))
    print(f"middle of Lake Victoria ({lat[row]:.3f}, {lon[col]:.3f}): {mean[row, col]:.1f} degC")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
