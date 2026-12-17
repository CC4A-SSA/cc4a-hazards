"""Measure the offset of the maximum temperature source against WMO station normals.

Usage::

    uv run python scripts/tmax_offsets_at_wmo_normals.py RUN_FILE OUT.csv [COMBINED.csv]

The WMO Climatological Standard Normals for 1991 to 2020 are the 30-year monthly means
that each meteorological service worked out for its own stations and sent to the World
Meteorological Organization. NOAA keeps the collection. For maximum temperature the
value is the mean of the daily maximum in each calendar month.

This is a check of the long-term level and nothing else. It is the most direct one
there is, because the level of the temperature source is itself a monthly climatology.
It differs from the other station checks in three ways: the years are 1991 to 2020, not
2015 to 2024; the values were computed by the services from their full records, not
from what reached the international archives; and not every country sent any. Kenya,
Namibia, Ethiopia and Mozambique did not.

For every station of sub-Saharan Africa in the collection, the script takes the mean of
the source's daily maxima in each calendar month of 1991 to 2020, in the cell the
station lies in, and compares the twelve values with the station's normals. ``bias`` is
the mean of the twelve differences, source minus station. A station is used if all
twelve normals are there, and it is not in a country whose submission is set aside (see
``SET_ASIDE``). There is no check that a station is where the list says it
is, because a normal has no day-to-day variation to test it with; ``cycle_correlation``
is the correlation of the two seasonal cycles and is given for information.

With a third argument, a table written by ``combine_tmax_offsets.py``, it also prints
how the two compare at the stations they share.
"""

from __future__ import annotations

import csv
import io
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from tmax_offsets_at_stations import cells, read_cells, summarise

from cc4a_hazards.config import load_run
from cc4a_hazards.sources import day_slice, open_daily

NORMALS = (
    "https://www.ncei.noaa.gov/data/oceans/archive/arc0216/0253808/6.6/data/0-data/"
    "data-composite-primary-parameters/wmo_normals_9120_TMAX.csv"
)
FIRST, LAST = 1991, 2020
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MISSING = -90.0
# Country names as the collection writes them, with the names and regions used elsewhere.
COUNTRIES: dict[str, tuple[str, str]] = {
    "Benin": ("Benin", "West"),
    "Burkina_Faso": ("Burkina Faso", "West"),
    "Cabo_Verde_Republic": ("Cabo Verde", "West"),
    "Cote_d'Ivoire": ("Cote d'Ivoire", "West"),
    "Gambia": ("Gambia", "West"),
    "Ghana": ("Ghana", "West"),
    "Guinea": ("Guinea", "West"),
    "Guinea_Bissau": ("Guinea-Bissau", "West"),
    "Mali": ("Mali", "West"),
    "Niger": ("Niger", "West"),
    "Nigeria": ("Nigeria", "West"),
    "Senegal": ("Senegal", "West"),
    "Togo": ("Togo", "West"),
    "Central_African_Republic": ("Central African Republic", "Central"),
    "Dem._Rep._Congo": ("DR Congo", "Central"),
    "Madagascar": ("Madagascar", "East"),
    "Mauritius": ("Mauritius", "East"),
    "Rwanda": ("Rwanda", "East"),
    "Seychelles": ("Seychelles", "East"),
    "Sudan": ("Sudan", "East"),
    "Tanzania": ("Tanzania", "East"),
    "Zambia": ("Zambia", "East"),
    "South_Africa": ("South Africa", "Southern"),
}
SET_ASIDE = {
    # Niger's values are about 4 degC above what the same stations report month by month
    # in CLIMAT messages (Niamey: a normal of 40.2 degC against 36.7 degC), and 34 degC in
    # January at Agadez. They look like the mean of each month's highest value, not the
    # mean of the daily maximum.
    "Niger": "values are not the mean daily maximum",
}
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
    "largest_monthly_bias",
    "smallest_monthly_bias",
    "cycle_correlation",
    "used",
)


@dataclass
class NormalStation:
    """One station and its twelve normals of maximum temperature, in degC."""

    code: str
    name: str
    country: str
    region: str
    lat: float
    lon: float
    height: float
    normals: NDArray[np.float64]


def stations() -> list[NormalStation]:
    """Fetch the collection and return the stations of sub-Saharan Africa."""
    request = urllib.request.Request(NORMALS, headers={"User-Agent": "data-pipeline/1.0"})
    with urllib.request.urlopen(request, timeout=120) as reply:
        text = reply.read().decode("utf-8", errors="replace")
    found = []
    for raw in csv.DictReader(io.StringIO(text)):
        row = {key.strip(): value.strip() for key, value in raw.items()}
        if row["Country"] not in COUNTRIES:
            continue
        country, region = COUNTRIES[row["Country"]]
        normals = np.array([float(row[month]) for month in MONTHS])
        normals[normals < MISSING] = np.nan
        found.append(
            NormalStation(
                row["ID"],
                row["Station"],
                country,
                region,
                float(row["Latitude"]),
                float(row["Longitude"]),
                float(row["Elevation"]),
                normals,
            )
        )
    return found


def compare(
    station: NormalStation, source: NDArray[np.int16], dates: NDArray[np.datetime64], fill: int
) -> dict[str, object] | None:
    """Compare one station's normals with its cell. ``None`` if the cell holds no data."""
    valid = source != fill
    if not valid.any():
        return None
    calendar = dates.astype("datetime64[M]").astype(int) % 12
    cube = np.array([source[valid & (calendar == m)].mean() / 10 for m in range(12)])
    difference = cube - station.normals
    there = np.isfinite(difference)
    if not there.any():
        return None
    cycle = float("nan")
    if there.sum() > 2 and station.normals[there].std() > 0 and cube[there].std() > 0:
        cycle = float(np.corrcoef(station.normals[there], cube[there])[0, 1])
    return {
        "station": station.code,
        # A station numbered 65338 by the WMO is 653380 in NOAA's station list.
        "usaf": f"{station.code[-5:]}0",
        "name": station.name,
        "country": station.country,
        "region": station.region,
        "lat": station.lat,
        "lon": station.lon,
        "height_m": station.height,
        "months": int(there.sum()),
        "station_mean": round(float(np.nanmean(station.normals)), 2),
        "source_mean": round(float(cube[there].mean()), 2),
        "bias": round(float(difference[there].mean()), 2),
        "largest_monthly_bias": round(float(np.nanmax(difference)), 2),
        "smallest_monthly_bias": round(float(np.nanmin(difference)), 2),
        "cycle_correlation": round(cycle, 3),
        "used": bool(there.all()) and station.country not in SET_ASIDE,
    }


def main(argv: list[str]) -> int:
    """Run the comparison and print the summary."""
    cfg = load_run(Path(argv[1]))
    cube = open_daily(cfg.sources.tmax)
    days = day_slice(cube, FIRST, LAST)
    found = stations()
    print(f"{len(found)} stations; reading the source at their cells", file=sys.stderr)
    series = read_cells(cube, cells(cube, found), days)
    dates = cube.dates[days]
    rows = [
        row
        for station, source in zip(found, series, strict=True)
        if (row := compare(station, source, dates, cube.fill)) is not None
    ]
    with Path(argv[2]).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    used = [row for row in rows if row["used"]]
    print(f"source: {cube.source.location()}")
    print(f"years: {FIRST} to {LAST}. Bias is source minus station normal, degC.")
    aside = sum(row["country"] in SET_ASIDE for row in rows)
    print(
        f"stations in the collection for sub-Saharan Africa: {len(found)}. In a cell with "
        f"data: {len(rows)}. Set aside: {aside} in {', '.join(SET_ASIDE)}. "
        f"Used (all twelve normals there): {len(used)}."
    )
    summarise(used, "region")
    summarise(used, "country")
    spread = np.array(
        [
            float(str(r["largest_monthly_bias"])) - float(str(r["smallest_monthly_bias"]))
            for r in used
        ]
    )
    print(
        f"\nwithin a station, the monthly bias runs over a range of {np.median(spread):.1f} "
        "degC at the median: how far the offset changes through the year."
    )
    if len(argv) > 3:
        with Path(argv[3]).open(encoding="utf-8") as handle:
            other = {row["key"]: row for row in csv.DictReader(handle)}
        print(f"\nagainst {argv[3]}: bias from the normals less bias there, at shared stations")
        print(f"  {'region':<10} {'stations':>8} {'median':>7} {'25%':>6} {'75%':>6}")
        regions = sorted({str(row["region"]) for row in used})
        for region in [*regions, "all"]:
            gaps = np.array(
                [
                    float(str(row["bias"])) - float(other[str(row["usaf"])]["bias"])
                    for row in used
                    if str(row["usaf"]) in other and region in ("all", row["region"])
                ]
            )
            if gaps.size:
                low, mid, high = np.percentile(gaps, [25, 50, 75])
                print(f"  {region:<10} {gaps.size:>8} {mid:>+7.2f} {low:>+6.2f} {high:>+6.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
