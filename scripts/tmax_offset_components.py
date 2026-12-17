"""Split the offset of the temperature source at each station into level and warming.

Usage::

    uv run python scripts/tmax_offset_components.py RUN_FILE COMBINED.csv GLBD_DIR OUT.csv

CHIRTS-ERA5 takes its long-term level from monthly CHIRTS, and its day-to-day weather
and its trend from ERA5. So an offset against a station today can come from either: a
level that was already wrong, or warming in the source that differs from warming at the
station. With ``S`` a station's mean daily maximum and ``E`` that of the source in the
station's cell, both by calendar month, the offset of 2015 to 2024 is the exact sum of

1. **the baseline offset**: ``E`` less ``S`` over 1981 to 2010; and
2. **the warming difference**: the source's change from 1981-2010 to 2015-2024, less the
   station's change over the same years.

Each is the mean over the twelve calendar months, in degC. Only CHIRTS-ERA5 is read, at
the revision pinned in ``RUN_FILE``.

Inputs:

- ``COMBINED.csv``: the stations, as ``combine_tmax_offsets.py`` writes them;
- ``GLBD_DIR``: an unpacked copy of the GLBD-FED daily maxima for 1981 to 2024 (see
  ``glbd.py``). Both periods of a station come from it, so that they are measured the
  same way.

A station's month counts in a year if it has at least 20 days. A calendar month counts
in the 1981 to 2010 mean with at least 10 such years, and in the 2015 to 2024 mean with
at least 5. A station is reported only when all twelve months count in both periods, in
the station data and in the source.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from glbd import fill
from gsod import Station
from numpy.typing import NDArray
from tmax_offsets_at_stations import cells, read_cells

from cc4a_hazards.config import load_run
from cc4a_hazards.sources import day_slice, open_daily

BASELINE, RECENT = (1981, 2010), (2015, 2024)
MIN_DAYS, MIN_BASE_YEARS, MIN_RECENT_YEARS = 20, 10, 5
PARTS = ("offset_2015_2024", "baseline_offset", "warming_difference")
COLUMNS = (
    "station",
    "name",
    "country",
    "region",
    "lat",
    "lon",
    "station_1981_2010",
    "source_1981_2010",
    "station_2015_2024",
    "source_2015_2024",
    "station_warming",
    "source_warming",
    *PARTS,
)


def monthly_climatology(
    days: NDArray[np.datetime64], values: NDArray[np.float64], years: tuple[int, int], least: int
) -> NDArray[np.float64]:
    """Return the mean daily maximum for each calendar month over the years given.

    Only months with at least ``MIN_DAYS`` days count, and a calendar month needs at
    least ``least`` such years; otherwise it is NaN.
    """
    year = days.astype("datetime64[Y]").astype(int) + 1970
    month = days.astype("datetime64[M]").astype(int) % 12
    keep = (year >= years[0]) & (year <= years[1]) & np.isfinite(values)
    out = np.full(12, np.nan)
    for m in range(12):
        means = []
        for y in range(years[0], years[1] + 1):
            pick = keep & (month == m) & (year == y)
            if pick.sum() >= MIN_DAYS:
                means.append(values[pick].mean())
        if len(means) >= least:
            out[m] = float(np.mean(means))
    return out


def median(rows: list[dict[str, object]], key: str) -> float:
    """Return the median of one column."""
    return float(np.median([float(str(row[key])) for row in rows]))


def main(argv: list[str]) -> int:
    """Split the offsets and print the summary."""
    cfg = load_run(Path(argv[1]))
    with Path(argv[2]).open(encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle) if row["key"]]
    info = {f"{row['key']}99999": row for row in rows}
    stations = [
        Station(code, row["name"], row["country"], row["region"], 0.0, 0.0, 0.0, [], [], [])
        for code, row in info.items()
    ]
    print(f"{len(stations)} stations; reading GLBD-FED", file=sys.stderr)
    found = fill(stations, Path(argv[3]), range(BASELINE[0], RECENT[1] + 1))
    for station in found:  # the positions of the combined table, as in the other checks
        station.lat = float(info[station.code]["lat"])
        station.lon = float(info[station.code]["lon"])
    print(f"{len(found)} with GLBD-FED data; reading the source", file=sys.stderr)
    cube = open_daily(cfg.sources.tmax)
    span = day_slice(cube, BASELINE[0], RECENT[1])
    series = read_cells(cube, cells(cube, found), span)
    dates = cube.dates[span]

    out: list[dict[str, object]] = []
    for index, station in enumerate(found):
        cell = series[index].astype(float)
        cell[series[index] == cube.fill] = np.nan
        cell /= 10
        days = np.array(station.days, dtype="datetime64[D]")
        values = np.array(station.tmax, dtype=float)
        parts = np.stack(
            [
                monthly_climatology(days, values, BASELINE, MIN_BASE_YEARS),
                monthly_climatology(dates, cell, BASELINE, MIN_BASE_YEARS),
                monthly_climatology(days, values, RECENT, MIN_RECENT_YEARS),
                monthly_climatology(dates, cell, RECENT, MIN_RECENT_YEARS),
            ]
        )
        if not np.isfinite(parts).all():
            continue
        s_base, e_base, s_recent, e_recent = (float(p.mean()) for p in parts)
        row = info[station.code]
        out.append(
            {
                "station": row["key"],
                "name": row["name"],
                "country": row["country"],
                "region": row["region"],
                "lat": row["lat"],
                "lon": row["lon"],
                "station_1981_2010": round(s_base, 2),
                "source_1981_2010": round(e_base, 2),
                "station_2015_2024": round(s_recent, 2),
                "source_2015_2024": round(e_recent, 2),
                "station_warming": round(s_recent - s_base, 2),
                "source_warming": round(e_recent - e_base, 2),
                "offset_2015_2024": round(e_recent - s_recent, 2),
                "baseline_offset": round(e_base - s_base, 2),
                "warming_difference": round((e_recent - e_base) - (s_recent - s_base), 2),
            }
        )
    with Path(argv[4]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(out)

    print(f"source: {cube.source.location()}")
    print(
        f"{len(out)} stations with all twelve months in both periods. Medians over stations, "
        "degC. For each station the last two columns add up to the first; their medians "
        "need not."
    )
    shown = ("station_warming", "source_warming", *PARTS)
    print(f"\n{'group':<26} {'stations':>8} " + " ".join(f"{p:>19}" for p in shown))
    groups = [("region", r) for r in sorted({str(o["region"]) for o in out})]
    groups += [("country", c) for c in sorted({str(o["country"]) for o in out})]
    for key, value in [*groups, ("all", "all")]:
        pick = [o for o in out if value == "all" or o[key] == value]
        if key == "country" and len(pick) < 3:
            continue
        print(
            f"{value:<26} {len(pick):>8} " + " ".join(f"{median(pick, p):>+19.2f}" for p in shown)
        )
    print("\nKenya, station by station")
    print(
        f"{'station':<24} {'stn 81-10':>9} {'src 81-10':>9} {'stn 15-24':>9} {'src 15-24':>9}"
        f" | {'offset now':>10} {'baseline':>9} {'warming':>8}"
    )
    kenya = sorted(
        (o for o in out if o["country"] == "Kenya"),
        key=lambda o: -float(str(o["offset_2015_2024"])),
    )
    for o in kenya:
        print(
            f"{str(o['name'])[:24]:<24} {o['station_1981_2010']:>9} {o['source_1981_2010']:>9} "
            f"{o['station_2015_2024']:>9} {o['source_2015_2024']:>9} | "
            f"{float(str(o['offset_2015_2024'])):>+10.2f} "
            f"{float(str(o['baseline_offset'])):>+9.2f} "
            f"{float(str(o['warming_difference'])):>+8.2f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
