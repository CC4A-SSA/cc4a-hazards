"""Add the height of each station's cell, and whether the sea is near, to a station table.

Usage::

    uv run --with xarray --with netCDF4 python scripts/station_cell_heights.py IN.csv OUT.csv

``IN.csv`` is a table written by one of the station checks. Three columns are added:

- ``cell_height_m``: the mean height of the ground in the 0.05 degree cell the station
  lies in, from the ETOPO 2022 global relief model of NOAA at one arc-minute, so nine
  values per cell;
- ``height_diff_m``: the station's height less the cell's. A station that stands above
  its cell is expected to be cooler than it, by about 0.5 to 0.9 degC per 100 m;
- ``sea_nearby``: True if any of the relief values in the station's cell or the eight
  cells around it is at or below sea level. A cell beside the sea mixes two climates.

The relief model is read over the network for the box of Africa, once. xarray and
netCDF4 are not dependencies of the package, so they are asked for on the command line.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np
import xarray as xr

RELIEF = (
    "https://www.ngdc.noaa.gov/thredds/dodsC/global/ETOPO2022/60s/"
    "60s_bed_elev_netcdf/ETOPO_2022_v1_60s_N90W180_bed.nc"
)
CELL = 0.05
BOX = (-27.0, -37.0, 61.0, 29.0)  # west, south, east, north


def main(argv: list[str]) -> int:
    """Add the three columns."""
    with Path(argv[1]).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    west, south, east, north = BOX
    relief = xr.open_dataset(RELIEF)["z"].sel(lat=slice(south, north), lon=slice(west, east)).load()
    lats, lons, heights = relief["lat"].values, relief["lon"].values, relief.values
    for row in rows:
        lat, lon = float(row["lat"]), float(row["lon"])
        bottom = math.floor(lat / CELL) * CELL
        left = math.floor(lon / CELL) * CELL
        inside = heights[
            np.ix_(
                (lats >= bottom) & (lats < bottom + CELL),
                (lons >= left) & (lons < left + CELL),
            )
        ]
        around = heights[
            np.ix_(
                (lats >= bottom - CELL) & (lats < bottom + 2 * CELL),
                (lons >= left - CELL) & (lons < left + 2 * CELL),
            )
        ]
        cell = float(inside.mean())
        station = float(row["height_m"]) if row["height_m"] not in ("", "nan") else float("nan")
        row["cell_height_m"] = f"{cell:.0f}"
        row["height_diff_m"] = "" if math.isnan(station) else f"{station - cell:.0f}"
        row["sea_nearby"] = str(bool((around <= 0).any()))
    with Path(argv[2]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    known = np.array([float(r["height_diff_m"]) for r in rows if r["height_diff_m"] != ""])
    print(
        f"{len(rows)} stations. Station above its cell by: median {np.median(known):+.0f} m, "
        f"middle half {np.percentile(known, 25):+.0f} to {np.percentile(known, 75):+.0f} m. "
        f"Within 100 m: {(np.abs(known) <= 100).mean():.0%}. "
        f"Sea nearby: {sum(r['sea_nearby'] == 'True' for r in rows)}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
