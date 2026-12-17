"""Make the station table that the ``tmax-offset`` stage is fitted on.

Usage::

    uv run python scripts/station_covariates.py RUN_FILE COMBINED.csv OUT.csv

``COMBINED.csv`` holds the offset of the temperature source at each station
(``bias``, source less station, degC), as ``combine_tmax_offsets.py`` writes it.
This script adds the values that describe each station's cell (decision 0010):

- from the sources pinned in ``RUN_FILE`` (CHIRTS-ERA5 daily maximum and minimum,
  CHIRPS rainfall), over the years of ``tmax_correction`` in the run file (2015 to
  2024 if it has none): ``tmax_mean``, ``tmax_range``, ``tmax_sd``, ``tmin_mean``,
  ``dtr_mean``, ``rain_mm``, ``rain_days``;
- from the ETOPO 2022 relief model: ``cell_height_m``, ``roughness_m``,
  ``coast_km``, and ``height_diff_m``, the station's height less its cell's.

The values are worked out by the package's own code (``cc4a_hazards.tmax_offset``),
the same code the stage uses for every cell of a run, so the two agree; the stage
checks that they do at the stations inside its box.

A station's cell is the source cell it falls in. Stations in a cell without data
are left out. The relief model is read over the network for the box of Africa,
which takes a few minutes; the sources about 15 minutes.

To use the table in a run, copy it to ``inputs/`` under the data root and give
its name and SHA-256 under ``tmax_correction`` in the run file.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from gsod import Station
from tmax_offsets_at_stations import cells, read_cells

from cc4a_hazards import relief
from cc4a_hazards.config import load_run
from cc4a_hazards.sources import day_slice, open_daily
from cc4a_hazards.tmax_offset import CellValues, Coast, decode, relief_values

BOX = (-37.0, 29.0, -27.0, 61.0)
"""South, north, west, east: the box of the station checks."""
DEFAULT_YEARS = (2015, 2024)
COLUMNS = (
    "tmax_mean",
    "tmax_range",
    "tmax_sd",
    "tmin_mean",
    "dtr_mean",
    "rain_mm",
    "rain_days",
    "cell_height_m",
    "height_diff_m",
    "roughness_m",
    "coast_km",
)


def main(argv: list[str]) -> int:
    """Write the station table with the values added."""
    cfg = load_run(Path(argv[1]))
    fix = cfg.tmax_correction
    years = (fix.first_year, fix.last_year) if fix else DEFAULT_YEARS
    with Path(argv[2]).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    stations = [
        Station(r["station"], "", "", "", float(r["lat"]), float(r["lon"]), 0.0, [], [], [])
        for r in rows
    ]
    tmax_cube = open_daily(cfg.sources.tmax)
    grid = tmax_cube.grid()
    where = cells(tmax_cube, stations)
    # Every source is read at the centre of the station's temperature cell, which never
    # lies on a cell edge: a station on an edge would otherwise fall in one cell of one
    # grid and the neighbouring cell of another.
    centres = [
        Station(
            s.code,
            "",
            "",
            "",
            grid.north - (w[0] + 0.5) * grid.res,
            grid.west + (w[1] + 0.5) * grid.res,
            0.0,
            [],
            [],
            [],
        )
        if w
        else s
        for s, w in zip(stations, where, strict=True)
    ]
    series = {}
    for name, cube in (
        ("tmax", tmax_cube),
        ("tmin", open_daily(cfg.sources.tmax.model_copy(update={"variable": "Tmin"}))),
        ("rain", open_daily(cfg.sources.rainfall)),
    ):
        print(f"reading {name}", file=sys.stderr)
        span = day_slice(cube, *years)
        series[name] = decode(read_cells(cube, cells(cube, centres), span).T, cube.fill)
        months = cube.dates[span].astype("datetime64[M]").astype(int) % 12
    sums = CellValues((len(rows),))
    sums.add(series["tmax"], series["tmin"], series["rain"], months)
    values = sums.values()

    keep = np.array([w is not None for w in where]) & np.isfinite(values["tmax_mean"])
    centre_lat = np.array([grid.north - (w[0] + 0.5) * grid.res if w else np.nan for w in where])
    centre_lon = np.array([grid.west + (w[1] + 0.5) * grid.res if w else np.nan for w in where])
    print("reading relief", file=sys.stderr)
    heights, zlats, zlons = relief.fetch(*BOX)
    found = relief_values(heights, zlats, zlons, centre_lat[keep], centre_lon[keep], grid.res)
    for name, part in found.items():
        values[name] = np.full(len(rows), np.nan)
        values[name][keep] = part
    values["coast_km"] = np.full(len(rows), np.nan)
    values["coast_km"][keep] = Coast().distance_km(centre_lat[keep], centre_lon[keep])
    height = np.array([float(r["height_m"]) if r.get("height_m") else np.nan for r in rows])
    values["height_diff_m"] = np.nan_to_num(height - values["cell_height_m"])

    with Path(argv[3]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*rows[0].keys(), *COLUMNS])
        writer.writeheader()
        for i, row in enumerate(rows):
            if keep[i]:
                writer.writerow({**row, **{c: round(float(values[c][i]), 6) for c in COLUMNS}})
    print(f"{int(keep.sum())} of {len(rows)} stations written to {argv[3]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
