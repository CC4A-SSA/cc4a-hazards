"""Compare the daily maximum temperature copy with weather-station maxima.

Usage::

    uv run python scripts/compare_tmax_with_stations.py RUN_FILE [FIRST_YEAR LAST_YEAR] [--monthly]

Reads the ``daily.zarr`` that ``cc4a-hazards acquire RUN_FILE`` built, and the Global
Surface Summary of the Day (GSOD) of NOAA's National Centers for Environmental
Information for a list of stations, fetched over HTTPS at run time. Nothing is kept on
disk. For each station it takes the cell the station lies in and prints, over the days
both have:

- the number of days compared;
- the mean maximum at the station and in the cube, in degC;
- the mean of cube minus station, and the mean absolute difference, in degC;
- the correlation of the two daily series;
- the number of days above 30 and above 35 degC in each.

With ``--monthly`` it prints instead the mean of cube minus station for each calendar
month. An offset that is the same in every month sits in the long-term level of the
cube, not in its weather.

What to keep in mind when reading the result:

- a cell is about 5.5 km across and a station is a point. Where the ground rises or
  falls steeply the two differ for that reason alone. The script prints the station's
  height so that such stations can be set aside;
- GSOD maxima marked ``*`` were not reported as a maximum but taken from the hourly
  reports of the day, so they can miss the true maximum and read low. The script
  reports the comparison for all days and for the days with an explicit maximum;
- the GSOD day runs on UTC and the station network's own day does not, so a day's
  maximum can fall on the neighbouring date.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import zarr
from gsod import Station, fetch

from cc4a_hazards.acquire import STORE
from cc4a_hazards.config import load_run
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.store import array_of, dates_of

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
STATIONS = {
    "63612099999": "Lodwar",
    "63624099999": "Mandera",
    "63641099999": "Marsabit",
    "63661099999": "Kitale",
    "63671099999": "Wajir",
    "63686099999": "Eldoret",
    "63708099999": "Kisumu",
    "63714099999": "Nakuru",
    "63717099999": "Nyeri",
    "63723099999": "Garissa",
    "63740099999": "Nairobi JKIA",
    "63766099999": "Makindu",
    "63793099999": "Voi",
    "63799099999": "Malindi",
    "63820099999": "Mombasa",
}


def main(argv: list[str]) -> int:
    """Print the comparison table."""
    monthly = "--monthly" in argv
    argv = [a for a in argv if a != "--monthly"]
    cfg = load_run(Path(argv[1]))
    first = int(argv[2]) if len(argv) > 2 else cfg.first_year
    last = int(argv[3]) if len(argv) > 3 else cfg.last_year
    directory = output_dir(cfg, get_stage("acquire"))
    if not is_complete(directory):
        print(f"run 'cc4a-hazards acquire {argv[1]}' first", file=sys.stderr)
        return 1
    group = zarr.open_group(directory / STORE, mode="r")
    tmax = array_of(group, "tmax")
    dates = dates_of(group)
    grid = cfg.grid()
    fill = tmax.fill_value

    print(f"{cfg.name}: cube minus station, {first} to {last}, degC")
    if monthly:
        print(f"{'station':<14} " + " ".join(f"{m:>5}" for m in MONTHS))
    else:
        print(
            f"{'station':<14} {'height':>6} {'days':>6} {'stn':>5} {'cube':>5} {'bias':>6} "
            f"{'abs':>5} {'corr':>5} {'>30 stn':>8} {'>30 cube':>8} {'>35 stn':>8} "
            f"{'>35 cube':>8} {'explicit':>8} {'bias':>6}"
        )
    biases = []
    for station, name in STATIONS.items():
        blank = Station(station, name, "Kenya", "East", np.nan, np.nan, np.nan, [], [], [])
        found = fetch(blank, range(first, last + 1))
        if not found.days:
            continue
        row = int((grid.north - found.lat) // grid.res)
        col = int((found.lon - grid.west) // grid.res)
        if not (0 <= row < grid.nrows and 0 <= col < grid.ncols):
            continue
        cell = np.asarray(tmax[:, row, col])
        position = {day: i for i, day in enumerate(dates)}
        pairs = [
            (cell[position[day]] / 10, value, explicit, int(str(day)[5:7]))
            for day, value, explicit in zip(found.days, found.tmax, found.explicit, strict=True)
            if day in position and cell[position[day]] != fill
        ]
        if len(pairs) < 30:
            continue
        cube, stn, explicit, month = (np.array(column) for column in zip(*pairs, strict=True))
        difference = cube - stn
        if monthly:
            cells = [
                f"{difference[month == m].mean():>+5.1f}" if (month == m).sum() >= 20 else "    -"
                for m in range(1, 13)
            ]
            print(f"{name:<14} " + " ".join(cells))
            continue
        flagged = explicit.astype(bool)
        explicit_bias = f"{difference[flagged].mean():+6.2f}" if flagged.sum() >= 30 else "     -"
        biases.append(difference.mean())
        print(
            f"{name:<14} {found.height:>6.0f} {difference.size:>6} {stn.mean():>5.1f} "
            f"{cube.mean():>5.1f} {difference.mean():>+6.2f} "
            f"{np.abs(difference).mean():>5.2f} {np.corrcoef(cube, stn)[0, 1]:>5.2f} "
            f"{int((stn > 30).sum()):>8} {int((cube > 30).sum()):>8} "
            f"{int((stn > 35).sum()):>8} {int((cube > 35).sum()):>8} "
            f"{int(flagged.sum()):>8} {explicit_bias}"
        )
    if biases:
        print(f"{'mean of stations':<40} {np.mean(biases):>+6.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
