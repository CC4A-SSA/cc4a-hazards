"""Check the level of the source's minimum temperature against official monthly means.

Usage::

    uv run python scripts/tmin_at_climat_stations.py STATION_TABLE FIRST LAST OUT.csv

The pipeline shifts the daily minimum by the same offset as the maximum (decision
0015), because no station check of the minimum had been made. This is that check, at
the stations of the offset model's table (``station_offsets_2015_2024.csv``), which
already holds the source's mean daily minimum in each station's cell over 2015 to 2024
(``tmin_mean``) and the offset of the maximum (``bias``). No source data is read.

For each station, the monthly mean of the daily minimum from CLIMAT reports, as
republished by Meteostat (CC BY 4.0), is fetched for the years given. A station is used
if every calendar month has at least two years; its level is the mean of its twelve
calendar-month means, so that months with fewer reports do not weigh more. The offset
of the minimum is the source's mean less that level (degC). Rows also carry the offset
of the maximum, their difference (the error of the source's day-night range), and the
station's distance from the sea (``coast_km``), to test the flaw in the range near
water (decision 0025).
"""

from __future__ import annotations

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from meteostat import MonthlyStation, african_stations, fetch_tmin

WORKERS = 8
MIN_YEARS_IN_MONTH = 2
COAST_BANDS = ((0, 10), (10, 25), (25, 50), (50, 100), (100, 1e9))
COLUMNS = (
    "station",
    "meteostat",
    "name",
    "country",
    "region",
    "lat",
    "lon",
    "months",
    "station_tmin",
    "source_tmin",
    "bias_tmin",
    "bias_tmax",
    "range_error",
    "coast_km",
)


def level(station: MonthlyStation) -> tuple[float, int] | None:
    """Mean of the twelve calendar-month means, or ``None`` if a month is short."""
    months = np.array(station.tmin_months).astype(int) % 12
    values = np.array(station.tmin, dtype=float)
    means = []
    for m in range(12):
        picked = values[months == m]
        if picked.size < MIN_YEARS_IN_MONTH:
            return None
        means.append(picked.mean())
    return float(np.mean(means)), int(values.size)


def summarise(rows: list[dict[str, object]], key: str, bands: bool = False) -> None:
    groups: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        if bands:
            km = float(str(row["coast_km"]))
            low, high = next(b for b in COAST_BANDS if b[0] <= km < b[1])
            name = f"{low:g} to {high:g} km" if high < 1e9 else f"{low:g} km or more"
        else:
            name = str(row[key])
        groups.setdefault(name, []).append(row)
    print(
        f"\nby {'distance from the sea' if bands else key}: stations, median offset of "
        "Tmin, of Tmax, median range error (Tmin offset less Tmax offset)"
    )
    for name, members in sorted(groups.items()):
        tmin = np.median([float(str(r["bias_tmin"])) for r in members])
        tmax = np.median([float(str(r["bias_tmax"])) for r in members])
        err = np.median([float(str(r["range_error"])) for r in members])
        print(f"  {name}: {len(members)}, {tmin:+.2f}, {tmax:+.2f}, {err:+.2f}")


def main(argv: list[str]) -> int:
    table, first, last, out = Path(argv[1]), int(argv[2]), int(argv[3]), Path(argv[4])
    with table.open(encoding="utf-8") as handle:
        used = [r for r in csv.DictReader(handle) if r["used"] == "True"]
    # A station is matched by its WMO number, or else by its number in NOAA's list.
    by_code = {r["station"]: r for r in used}
    by_usaf = {r["key"]: r for r in used}
    stations = []
    rows: dict[str, dict[str, str]] = {}
    for s in african_stations():
        row = by_code.get(s.code) or (by_usaf.get(s.usaf) if s.usaf else None)
        if row is not None and s.code not in rows:
            rows[s.code] = row
            stations.append(s)
    print(f"{len(used)} stations in the table; {len(stations)} found in Meteostat", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        stations = list(pool.map(lambda s: fetch_tmin(s, first, last), stations))
    found = []
    for station in stations:
        got = level(station) if station.tmin else None
        if got is None:
            continue
        mean, months = got
        row = rows[station.code]
        source = float(row["tmin_mean"])
        bias_tmax = float(row["bias"])
        found.append(
            {
                "station": row["station"],
                "meteostat": station.code,
                "name": row["name"],
                "country": row["country"],
                "region": row["region"],
                "lat": row["lat"],
                "lon": row["lon"],
                "months": months,
                "station_tmin": round(mean, 2),
                "source_tmin": round(source, 2),
                "bias_tmin": round(source - mean, 2),
                "bias_tmax": round(bias_tmax, 2),
                "range_error": round(source - mean - bias_tmax, 2),
                "coast_km": round(float(row["coast_km"]), 1),
            }
        )
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(found)
    with_tmin = sum(1 for s in stations if s.tmin)
    print(f"years {first} to {last}. Offsets are source less station, degC.")
    print(
        f"stations with CLIMAT minima: {with_tmin}; with every calendar month at least "
        f"{MIN_YEARS_IN_MONTH} years: {len(found)}"
    )
    if found:
        tmin = np.array([float(str(r["bias_tmin"])) for r in found])
        err = np.array([float(str(r["range_error"])) for r in found])
        print(
            f"all: median Tmin offset {np.median(tmin):+.2f}, median range error "
            f"{np.median(err):+.2f}, range error within 1 degC at {np.mean(np.abs(err) <= 1):.0%}"
        )
        summarise(found, "region")
        summarise(found, "coast_km", bands=True)
        summarise(found, "country")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
