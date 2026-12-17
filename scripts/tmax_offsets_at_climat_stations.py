"""Measure the offset of the maximum temperature source against official monthly means.

Usage::

    uv run python scripts/tmax_offsets_at_climat_stations.py RUN_FILE FIRST LAST OUT.csv

A second, separate check of the level of the temperature source, beside
``tmax_offsets_at_stations.py``. That script uses daily maxima from NOAA's archive,
some of which are worked out from hourly reports and can read low. This one uses the
monthly mean of the daily maximum that national meteorological services report to the
World Meteorological Organization in CLIMAT messages, as republished by Meteostat. It
is a mean of the maximum thermometer, and it reaches stations whose daily data is not
in NOAA's archive.

For every station of sub-Saharan Africa with such months in the years given, the script
takes the mean of the source's daily maxima over the same month, in the cell the
station lies in, and compares the two. A month of the source is used if at least 25 of
its days hold data.

A station is used if it has at least 24 months in common with the source, and its
month-to-month departures from its own calendar-month means correlate with the source's
at 0.5 or more. As in the daily check, no station is dropped for disagreeing about the
level.

It writes one row per station, with the bias in each calendar month too, and prints a
summary by region and by country. The column ``usaf`` is the station's number in NOAA's
list, where there is one, so the two checks can be compared station by station with
``combine_tmax_offsets.py``.
"""

from __future__ import annotations

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from meteostat import MonthlyStation, african_stations, fetch
from numpy.typing import NDArray
from tmax_offsets_at_stations import MIN_CORRELATION, cells, read_cells, summarise

from cc4a_hazards.config import load_run
from cc4a_hazards.sources import day_slice, open_daily

MIN_MONTHS = 24
MIN_DAYS_IN_MONTH = 25
WORKERS = 8
MIN_YEARS_IN_MONTH = 2
MONTH_COLUMNS = tuple(f"bias_m{m:02d}" for m in range(1, 13))
"""The bias in each calendar month, where it has at least ``MIN_YEARS_IN_MONTH`` years."""
COLUMNS = (
    "station",
    "usaf",
    "name",
    "country",
    "region",
    "lat",
    "lon",
    "height_m",
    "months",
    "station_mean",
    "source_mean",
    "bias",
    "mean_abs_diff",
    "anomaly_correlation",
    "used",
    *MONTH_COLUMNS,
)


def monthly_means(
    source: NDArray[np.int16], dates: NDArray[np.datetime64], fill: int
) -> dict[np.datetime64, float]:
    """Return the mean of a cell's daily maxima for each month with enough days, in degC."""
    months = dates.astype("datetime64[M]")
    valid = source != fill
    means = {}
    for month in np.unique(months):
        days = (months == month) & valid
        if days.sum() >= MIN_DAYS_IN_MONTH:
            means[month] = float(source[days].mean()) / 10
    return means


def compare(
    station: MonthlyStation, source: NDArray[np.int16], dates: NDArray[np.datetime64], fill: int
) -> dict[str, object] | None:
    """Compare one station with its cell. ``None`` if they share no month."""
    means = monthly_means(source, dates, fill)
    pairs = [
        (month, value, means[month])
        for month, value in zip(station.months, station.tmax, strict=True)
        if month in means
    ]
    if not pairs:
        return None
    month, stn, cube = (np.array(column) for column in zip(*pairs, strict=True))
    stn, cube = stn.astype(float), cube.astype(float)
    calendar = month.astype("datetime64[M]").astype(int) % 12
    stn_anomaly, cube_anomaly = stn.copy(), cube.copy()
    for m in range(12):
        if (calendar == m).any():
            stn_anomaly[calendar == m] -= stn[calendar == m].mean()
            cube_anomaly[calendar == m] -= cube[calendar == m].mean()
    varies = stn_anomaly.std() > 0 and cube_anomaly.std() > 0
    correlation = float(np.corrcoef(stn_anomaly, cube_anomaly)[0, 1]) if varies else float("nan")
    difference = cube - stn
    by_month = {
        column: round(float(difference[calendar == m].mean()), 2)
        if (calendar == m).sum() >= MIN_YEARS_IN_MONTH
        else ""
        for m, column in enumerate(MONTH_COLUMNS)
    }
    return {
        "station": station.code,
        "usaf": station.usaf,
        "name": station.name,
        "country": station.country,
        "region": station.region,
        "lat": round(station.lat, 4),
        "lon": round(station.lon, 4),
        "height_m": station.height,
        "months": int(stn.size),
        "station_mean": round(float(stn.mean()), 2),
        "source_mean": round(float(cube.mean()), 2),
        "bias": round(float(difference.mean()), 2),
        "mean_abs_diff": round(float(np.abs(difference).mean()), 2),
        "anomaly_correlation": round(correlation, 3),
        "used": bool(stn.size >= MIN_MONTHS and correlation >= MIN_CORRELATION),
        **by_month,
    }


def main(argv: list[str]) -> int:
    """Run the comparison and print the summary."""
    cfg = load_run(Path(argv[1]))
    first, last, out = int(argv[2]), int(argv[3]), Path(argv[4])
    cube = open_daily(cfg.sources.tmax)
    days = day_slice(cube, first, last)
    stations = african_stations()
    listed = len(stations)
    print(f"{listed} stations listed; fetching their monthly means", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        stations = list(pool.map(lambda s: fetch(s, first, last), stations))
    stations = [s for s in stations if s.months]
    print(f"{len(stations)} stations have CLIMAT months", file=sys.stderr)
    series = read_cells(cube, cells(cube, stations), days)
    dates = cube.dates[days]
    rows = [
        row
        for station, source in zip(stations, series, strict=True)
        if (row := compare(station, source, dates, cube.fill)) is not None
    ]
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    used = [row for row in rows if row["used"]]
    short = sum(int(str(row["months"])) < MIN_MONTHS for row in rows if not row["used"])
    print(f"source: {cube.source.location()}")
    print(f"years: {first} to {last}. Bias is source minus station, degC, on monthly means.")
    print(
        f"stations listed: {listed}. With CLIMAT months of maximum temperature: "
        f"{len(stations)}. In a cell with data: {len(rows)}. Used (at least {MIN_MONTHS} "
        f"months, anomaly correlation at least {MIN_CORRELATION}): {len(used)}. Not used: "
        f"{short} with too few months, {len(rows) - len(used) - short} with too low a "
        "correlation."
    )
    summarise(used, "region")
    summarise(used, "country")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
