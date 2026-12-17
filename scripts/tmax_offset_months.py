"""Write the station and the source side by side for every month, at every combined station.

Usage::

    uv run python scripts/tmax_offset_months.py RUN_FILE COMBINED.csv GLBD_DIR OUT.csv

The station checks give one offset per station. To ask whether the offset of the
temperature source changes with the calendar month, the months themselves are needed.
For each station of ``COMBINED.csv`` (written by ``combine_tmax_offsets.py``) this
script takes the same kind of station data the combined table used for it:

- *monthly means*: the CLIMAT monthly means republished by Meteostat;
- *cleaned daily*: GLBD-FED daily maxima, from the unpacked copy in ``GLBD_DIR``;
- *NOAA daily*: NOAA's Global Surface Summary of the Day.

For daily data a month counts if it has at least 20 days. The source is CHIRTS-ERA5 at
the revision pinned in ``RUN_FILE``, in the station's cell, and a month counts if at
least 25 of its days hold data. Years 2015 to 2024, as in the other checks.

``OUT.csv`` has one row per station and month that both sides have: the station, its
kind of data, the year and month, and the two monthly means in degC.
"""

from __future__ import annotations

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from glbd import fill
from gsod import Station
from gsod import fetch as fetch_daily
from meteostat import MonthlyStation
from meteostat import fetch as fetch_monthly
from numpy.typing import NDArray
from tmax_offsets_at_stations import cells, read_cells

from cc4a_hazards.config import load_run
from cc4a_hazards.sources import day_slice, open_daily

YEARS = (2015, 2024)
MIN_STATION_DAYS = 20
MIN_SOURCE_DAYS = 25
WORKERS = 8
COLUMNS = (
    "station",
    "kind",
    "name",
    "country",
    "region",
    "lat",
    "lon",
    "year",
    "month",
    "station_tmax",
    "source_tmax",
)

Months = dict[tuple[int, int], float]


def daily_to_months(days: list[np.datetime64], values: list[float]) -> Months:
    """Return the mean of each (year, month) with enough days."""
    if not days:
        return {}
    when = np.array(days, dtype="datetime64[D]").astype("datetime64[M]")
    tmax = np.array(values, dtype=float)
    out: Months = {}
    for month in np.unique(when):
        pick = when == month
        if pick.sum() >= MIN_STATION_DAYS:
            number = int(month.astype(int))
            out[(1970 + number // 12, number % 12 + 1)] = float(tmax[pick].mean())
    return out


def source_months(
    series: NDArray[np.int16], dates: NDArray[np.datetime64], fill_value: int
) -> Months:
    """Return the source's mean daily maximum for each (year, month) with enough days."""
    when = dates.astype("datetime64[M]")
    valid = series != fill_value
    out: Months = {}
    for month in np.unique(when):
        pick = (when == month) & valid
        if pick.sum() >= MIN_SOURCE_DAYS:
            number = int(month.astype(int))
            out[(1970 + number // 12, number % 12 + 1)] = float(series[pick].mean()) / 10
    return out


def station_months(rows: list[dict[str, str]], glbd_dir: Path) -> list[Months]:
    """Return the station's monthly means, from the kind of data the combined table used."""
    years = range(YEARS[0], YEARS[1] + 1)

    def daily(row: dict[str, str]) -> Station:
        return Station(
            row["station"], row["name"], row["country"], row["region"], 0.0, 0.0, 0.0, [], [], []
        )

    cleaned = {row["station"]: daily(row) for row in rows if row["kind"] == "cleaned daily"}
    print(f"reading GLBD-FED for {len(cleaned)} stations", file=sys.stderr)
    fill(list(cleaned.values()), glbd_dir, years)

    def one(row: dict[str, str]) -> Months:
        if row["kind"] == "cleaned daily":
            station = cleaned[row["station"]]
            return daily_to_months(station.days, station.tmax)
        if row["kind"] == "NOAA daily":
            station = fetch_daily(daily(row), years)
            return daily_to_months(station.days, station.tmax)
        monthly = MonthlyStation(
            row["station"], row["name"], row["country"], row["region"], 0.0, 0.0, 0.0, row["key"]
        )
        monthly = fetch_monthly(monthly, *YEARS)
        out: Months = {}
        for month, value in zip(monthly.months, monthly.tmax, strict=True):
            number = int(month.astype(int))
            out[(1970 + number // 12, number % 12 + 1)] = float(value)
        return out

    print("fetching monthly means and NOAA daily maxima", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(one, rows))


def main(argv: list[str]) -> int:
    """Write the monthly pairs."""
    cfg = load_run(Path(argv[1]))
    with Path(argv[2]).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    stations = station_months(rows, Path(argv[3]))
    cube = open_daily(cfg.sources.tmax)
    span = day_slice(cube, *YEARS)
    where = [
        Station(r["station"], "", "", "", float(r["lat"]), float(r["lon"]), 0.0, [], [], [])
        for r in rows
    ]
    series = read_cells(cube, cells(cube, where), span)
    dates = cube.dates[span]
    written = 0
    with Path(argv[4]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for row, months, cell in zip(rows, stations, series, strict=True):
            source = source_months(cell, dates, cube.fill)
            for (year, month), value in sorted(months.items()):
                if (year, month) not in source:
                    continue
                writer.writerow(
                    {
                        **{key: row[key] for key in COLUMNS[:7] if key != "kind"},
                        "kind": row["kind"],
                        "year": year,
                        "month": month,
                        "station_tmax": round(value, 2),
                        "source_tmax": round(source[(year, month)], 2),
                    }
                )
                written += 1
    print(f"{written} station-months from {len(rows)} stations written", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
