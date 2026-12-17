"""Measure the offset of the maximum temperature source at stations across Africa.

Usage::

    uv run python scripts/tmax_offsets_at_stations.py RUN_FILE FIRST_YEAR LAST_YEAR OUT.csv
    uv run python scripts/tmax_offsets_at_stations.py RUN_FILE FIRST_YEAR LAST_YEAR OUT.csv GLBD_DIR
    uv run python scripts/tmax_offsets_at_stations.py --summarise OUT.csv

For every weather station of sub-Saharan Africa that NOAA's Global Surface Summary of
the Day lists as active in the years given, the script compares the station's daily
maximum temperature with the cell of the temperature source the station lies in, over
the days both have. The source is read straight from the store pinned in ``RUN_FILE``
(its ``sources.tmax``), so no run has to be built first. Only the chunks that hold a
station are read.

With a fifth argument the station maxima are read from an unpacked copy of the GLBD-FED
dataset in that directory (see ``glbd.py``), not fetched from the Global Surface Summary
of the Day. GLBD-FED is built from the same stations' sub-daily reports with one fixed
24-hour window, and is the cleaner of the two.

It writes one row per station to ``OUT.csv`` and prints a summary: by region, by
country, by height, on days with a reported maximum, for days above 35 degC, and the
stations furthest off. The second form prints the same summary from a file written
earlier, without fetching anything.

Which stations count
--------------------
A station's day is dropped when its maximum is more than 15 degC from the median of that
calendar month at that station: a miscoded value. A station is then used if

- it has at least 730 days in common with the source, and
- its day-to-day departures from its own monthly means correlate with the source's at
  0.5 or more.

The second rule removes stations that are not where the station list says they are, and
stations whose record is not temperature at all. It does not look at the level, so a
station is never dropped for disagreeing with the source about how warm the place is.
That is the point of the check.

Reading the result
------------------
- ``bias`` is the mean of source minus station, in degC. Positive: the source is warmer.
- A cell is about 5.5 km across and a station is a point. In steep terrain they differ
  for that reason alone, in either direction.
- Maxima taken from hourly reports (not ``explicit``) can miss the peak and read low.
  ``bias_explicit`` uses only days with a reported maximum.
- Station positions in the list are sometimes rounded or wrong. A wrong position puts
  the station in the wrong cell.
"""

from __future__ import annotations

import csv
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from glbd import fill
from gsod import Station, african_stations, fetch
from numpy.typing import NDArray

from cc4a_hazards.config import load_run
from cc4a_hazards.sources import DailyCube, Throttle, day_slice, open_daily, read_block

MIN_DAYS = 730
MIN_CORRELATION = 0.5
MAX_FROM_MEDIAN = 15.0
EXPLICIT_DAYS = 100
WORKERS = 8
COLUMNS = (
    "station",
    "name",
    "country",
    "region",
    "lat",
    "lon",
    "height_m",
    "days",
    "station_mean",
    "source_mean",
    "bias",
    "mean_abs_diff",
    "anomaly_correlation",
    "explicit_days",
    "bias_explicit",
    "days_above_35_station",
    "days_above_35_source",
    "used",
)


def cells(cube: DailyCube, stations: list[Station]) -> list[tuple[int, int] | None]:
    """Return the row and column of the source cell each station lies in, or ``None``."""
    grid = cube.grid()
    found: list[tuple[int, int] | None] = []
    for station in stations:
        row = math.floor((grid.north - station.lat) / grid.res)
        col = math.floor((station.lon - grid.west) / grid.res)
        inside = 0 <= row < grid.nrows and 0 <= col < grid.ncols
        found.append((row, col) if inside else None)
    return found


def read_cells(
    cube: DailyCube, where: list[tuple[int, int] | None], days: slice
) -> NDArray[np.int16]:
    """Read the source at the stations' cells: one series per station, in stored tenths.

    The source is read one chunk at a time, and only chunks that hold a station.
    """
    t_size, r_size, c_size = cube.array.chunks
    series = np.full((len(where), days.stop - days.start), cube.fill, dtype=np.int16)
    by_chunk: dict[tuple[int, int], list[int]] = {}
    for index, cell in enumerate(where):
        if cell is not None:
            by_chunk.setdefault((cell[0] // r_size, cell[1] // c_size), []).append(index)
    spans = [
        slice(max(start, days.start), min(start + t_size, days.stop))
        for start in range(days.start // t_size * t_size, days.stop, t_size)
    ]
    jobs = [(span, chunk) for chunk in by_chunk for span in spans]
    throttle = Throttle()

    def one(job: tuple[slice, tuple[int, int]]) -> None:
        span, (r, c) = job
        rows = slice(r * r_size, min((r + 1) * r_size, cube.lats.size))
        cols = slice(c * c_size, min((c + 1) * c_size, cube.lons.size))
        block = read_block(cube, span, rows, cols, throttle)
        for index in by_chunk[(r, c)]:
            cell = where[index]
            assert cell is not None
            values = block[:, cell[0] - rows.start, cell[1] - cols.start]
            series[index, span.start - days.start : span.stop - days.start] = values

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for done, _ in enumerate(pool.map(one, jobs), start=1):
            if done % 100 == 0 or done == len(jobs):
                print(f"  source: {done} of {len(jobs)} chunks", file=sys.stderr)
    return series


def compare(
    station: Station, source: NDArray[np.int16], dates: NDArray[np.datetime64], fill: int
) -> dict[str, object] | None:
    """Compare one station with its cell. ``None`` if they share no day."""
    position = {day: i for i, day in enumerate(dates)}
    rows = [
        (position[day], value, explicit)
        for day, value, explicit in zip(station.days, station.tmax, station.explicit, strict=True)
        if day in position and source[position[day]] != fill
    ]
    if not rows:
        return None
    index, stn, explicit = (np.array(column) for column in zip(*rows, strict=True))
    index = index.astype(int)
    explicit = explicit.astype(bool)
    month = dates[index].astype("datetime64[M]").astype(int) % 12
    medians = np.array([np.median(stn[month == m]) if (month == m).any() else 0 for m in range(12)])
    keep = np.abs(stn - medians[month]) <= MAX_FROM_MEDIAN
    index, stn, explicit, month = index[keep], stn[keep], explicit[keep], month[keep]
    cube = source[index] / 10
    difference = cube - stn
    stn_anomaly, cube_anomaly = stn.copy(), cube.copy()
    for m in range(12):
        if (month == m).any():
            stn_anomaly[month == m] -= stn[month == m].mean()
            cube_anomaly[month == m] -= cube[month == m].mean()
    varies = stn_anomaly.std() > 0 and cube_anomaly.std() > 0
    correlation = float(np.corrcoef(stn_anomaly, cube_anomaly)[0, 1]) if varies else float("nan")
    enough_explicit = int(explicit.sum()) >= EXPLICIT_DAYS
    return {
        "station": station.code,
        "name": station.name,
        "country": station.country,
        "region": station.region,
        "lat": round(station.lat, 4),
        "lon": round(station.lon, 4),
        "height_m": station.height,
        "days": int(stn.size),
        "station_mean": round(float(stn.mean()), 2),
        "source_mean": round(float(cube.mean()), 2),
        "bias": round(float(difference.mean()), 2),
        "mean_abs_diff": round(float(np.abs(difference).mean()), 2),
        "anomaly_correlation": round(correlation, 3),
        "explicit_days": int(explicit.sum()),
        "bias_explicit": round(float(difference[explicit].mean()), 2) if enough_explicit else "",
        "days_above_35_station": int((stn > 35).sum()),
        "days_above_35_source": int((cube > 35).sum()),
        "used": bool(stn.size >= MIN_DAYS and correlation >= MIN_CORRELATION),
    }


def summarise(rows: list[dict[str, object]], key: str) -> None:
    """Print the spread of the bias over the stations used, grouped by a column."""
    print(
        f"\n{key:<26} {'stations':>8} {'median':>7} {'25%':>6} {'75%':>6} {'within 1':>9} "
        f"{'above +2':>9} {'below -2':>9}"
    )
    groups = sorted({str(row[key]) for row in rows})
    for group in [*groups, "all"]:
        bias = np.array([float(str(r["bias"])) for r in rows if group in ("all", r[key])])
        if bias.size == 0:
            continue
        low, mid, high = np.percentile(bias, [25, 50, 75])
        print(
            f"{group:<26} {bias.size:>8} {mid:>+7.2f} {low:>+6.2f} {high:>+6.2f} "
            f"{(np.abs(bias) <= 1).mean():>9.0%} {(bias > 2).mean():>9.0%} "
            f"{(bias < -2).mean():>9.0%}"
        )


def _bias(rows: list[dict[str, object]]) -> NDArray[np.float64]:
    return np.array([float(str(row["bias"])) for row in rows])


def report(rows: list[dict[str, object]]) -> None:
    """Print every summary of a station table."""
    used = [row for row in rows if str(row["used"]) == "True"]
    unused = [row for row in rows if str(row["used"]) != "True"]
    short = sum(int(str(row["days"])) < MIN_DAYS for row in unused)
    print(
        f"stations in a cell with data: {len(rows)}. Used (at least {MIN_DAYS} days, anomaly "
        f"correlation at least {MIN_CORRELATION}): {len(used)}. Not used: {short} with too "
        f"few days, {len(unused) - short} with too low a correlation."
    )
    summarise(used, "region")
    summarise(used, "country")
    countries = sorted({str(row["country"]) for row in used})
    medians = [float(np.median(_bias([r for r in used if r["country"] == c]))) for c in countries]
    print(
        f"\nmedian of the country medians: {np.median(medians):+.2f} over {len(medians)} "
        f"countries. Countries with a median above +1: {sum(m > 1 for m in medians)}; "
        f"below -1: {sum(m < -1 for m in medians)}."
    )
    correlation = np.mean([float(str(row["anomaly_correlation"])) for row in used])
    print(f"mean anomaly correlation of the stations used: {correlation:.2f}")

    print("\ndays with a reported maximum, against all days at the same stations (median bias)")
    regions = sorted({str(row["region"]) for row in used})
    for region in [*regions, "all"]:
        group = [
            row
            for row in used
            if region in ("all", row["region"]) and str(row["bias_explicit"]) != ""
        ]
        reported = np.median([float(str(row["bias_explicit"])) for row in group])
        print(
            f"{region:<10} {len(group):>4} stations  reported {reported:>+6.2f}  "
            f"all days {np.median(_bias(group)):>+6.2f}"
        )

    print("\ndays above 35 degC, summed over the stations used")
    for region in [*regions, "Kenya"]:
        group = [row for row in used if region in (row["region"], row["country"])]
        station = sum(int(str(row["days_above_35_station"])) for row in group)
        source = sum(int(str(row["days_above_35_source"])) for row in group)
        print(
            f"{region:<10} station {station:>7}  source {source:>7}  ratio {source / station:.2f}"
        )

    print("\nby height of the station (median bias)")
    for low, high in ((-100, 300), (300, 1000), (1000, 1500), (1500, 5000)):
        group = [row for row in used if low <= float(str(row["height_m"]) or "nan") < high]
        print(
            f"{low:>5} to {high:<5} m  {len(group):>4} stations  {np.median(_bias(group)):>+6.2f}"
        )

    ordered = sorted(used, key=lambda row: float(str(row["bias"])))
    for label, group in (("source coolest", ordered[:8]), ("source warmest", ordered[:-9:-1])):
        print(f"\n{label}")
        for row in group:
            print(f"  {float(str(row['bias'])):>+6.2f}  {row['name']}, {row['country']}")


def main(argv: list[str]) -> int:
    """Run the comparison, or summarise a table written earlier."""
    if argv[1] == "--summarise":
        with Path(argv[2]).open(encoding="utf-8") as handle:
            report(list(csv.DictReader(handle)))
        return 0
    cfg = load_run(Path(argv[1]))
    first, last, out = int(argv[2]), int(argv[3]), Path(argv[4])
    cube = open_daily(cfg.sources.tmax)
    days = day_slice(cube, first, last)
    stations = african_stations(first, last)
    listed = len(stations)
    if len(argv) > 5:
        print(f"{listed} stations listed; reading their daily maxima", file=sys.stderr)
        stations = fill(stations, Path(argv[5]), range(first, last + 1))
    else:
        print(f"{listed} stations listed; fetching their daily maxima", file=sys.stderr)
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            stations = list(pool.map(lambda s: fetch(s, range(first, last + 1)), stations))
        stations = [s for s in stations if s.days]
    where = cells(cube, stations)
    series = read_cells(cube, where, days)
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
    print(f"source: {cube.source.location()}")
    print(f"years: {first} to {last}. Bias is source minus station, degC.")
    print(f"stations listed: {listed}. With daily maxima in these years: {len(stations)}.")
    report(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
