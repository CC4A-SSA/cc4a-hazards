"""Put the three station checks of the temperature source together.

Usage::

    uv run python scripts/combine_tmax_offsets.py MONTHLY.csv CLEANED.csv NOAA.csv [OUT.csv]

The three tables hold the bias of the source at each station, measured against three
kinds of station data, in falling order of trust:

- ``MONTHLY.csv``: monthly means of the daily maximum that meteorological services
  report (``tmax_offsets_at_climat_stations.py``);
- ``CLEANED.csv``: daily maxima rebuilt from sub-daily reports for one fixed 24-hour
  window, GLBD-FED (``tmax_offsets_at_stations.py`` with a GLBD-FED directory);
- ``NOAA.csv``: daily maxima of NOAA's Global Surface Summary of the Day, which are
  known to read warm where a day's reports straddle midnight UTC
  (``tmax_offsets_at_stations.py``).

A station is recognised across the tables by its number in NOAA's station list. Run
``station_cell_heights.py`` on each table first if the height and coast checks of
part 4 are wanted.

It prints four things.

1. *Do the kinds of station data agree?* At stations used in two tables, the bias from
   one less the bias from the other, by region. Then, by country, how the NOAA daily
   archive compares with the better kind available there.
2. *Every station once.* A station takes its bias from the most trusted table that
   used it. Where the NOAA archive disagrees with the better kinds in a country (a
   median gap above 0.5 degC over at least five stations), stations that have only
   NOAA data there are left out.
3. *The offset by region and country, with how sure it is.* The median; a 95 %
   interval from resampling one-degree squares 2,000 times, so that a cluster of
   stations counts once; the median when each country counts once; and the share of
   stations within 1 degC, and more than 2 degC warm or cool.
4. *Does it survive the usual objections?* The regional medians again: for stations
   within 100 m of their cell's height; for stations with no sea nearby; after
   adjusting for the height difference at three lapse rates; and without the rule that
   a station must follow the source day by day.

With a fourth argument it writes the combined table, which ``plot_tmax_offsets.py``
can draw.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

RESAMPLES = 2000
SEED = 20261123
MAX_GAP = 0.5
MIN_PAIRS = 5
ENOUGH = {"days": 730, "months": 24}
LAPSE_RATES = (4.5, 6.5, 8.8)
"""degC per km. The range found for daily maximum temperature in the tropics."""
NEAR_HEIGHT = 100.0

Row = dict[str, str]


def read(path: str, kind: str) -> list[Row]:
    """Read a station table and give each row its kind and a key shared across tables."""
    with Path(path).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["kind"] = kind
        row["key"] = row.get("usaf") or row["station"][:6]
        row["square"] = f"{np.floor(float(row['lat'])):.0f},{np.floor(float(row['lon'])):.0f}"
        count = "months" if "months" in row else "days"
        row["enough"] = str(int(row[count]) >= ENOUGH[count])
    return rows


def used(rows: list[Row]) -> dict[str, Row]:
    """Return the rows that were used, by key."""
    return {row["key"]: row for row in rows if row["used"] == "True" and row["key"]}


def bias(rows: list[Row]) -> NDArray[np.float64]:
    """Return the bias of each row."""
    return np.array([float(row["bias"]) for row in rows])


def square_interval(rows: list[Row], rng: np.random.Generator) -> tuple[float, float]:
    """Return a 95 % interval for the median, resampling one-degree squares."""
    squares: dict[str, list[float]] = {}
    for row in rows:
        squares.setdefault(row["square"], []).append(float(row["bias"]))
    values = np.array([np.median(v) for v in squares.values()])
    picks = rng.integers(0, values.size, size=(RESAMPLES, values.size))
    low, high = np.percentile(np.median(values[picks], axis=1), [2.5, 97.5])
    return float(low), float(high)


def once_per(rows: list[Row], key: str) -> float:
    """Return the median over groups of the median bias in each group."""
    groups: dict[str, list[float]] = {}
    for row in rows:
        groups.setdefault(row[key], []).append(float(row["bias"]))
    return float(np.median([np.median(v) for v in groups.values()]))


def agreement(name: str, first: dict[str, Row], second: dict[str, Row], regions: list[str]) -> None:
    """Print the gap between two kinds of station data at the stations they share."""
    print(f"\n{name}")
    print(f"  {'region':<10} {'stations':>8} {'median':>7} {'25%':>6} {'75%':>6}")
    for region in [*regions, "all"]:
        gaps = np.array(
            [
                float(first[key]["bias"]) - float(second[key]["bias"])
                for key in first.keys() & second.keys()
                if region in ("all", first[key]["region"])
            ]
        )
        if gaps.size:
            low, mid, high = np.percentile(gaps, [25, 50, 75])
            print(f"  {region:<10} {gaps.size:>8} {mid:>+7.2f} {low:>+6.2f} {high:>+6.2f}")


def medians(label: str, rows: list[Row], regions: list[str]) -> None:
    """Print one line of regional medians."""
    cells = []
    for region in [*regions, "all"]:
        group = [row for row in rows if region in ("all", row["region"])]
        cells.append(
            f"{np.median(bias(group)):>+6.2f} ({len(group):>3})" if group else f"{'-':>12}"
        )
    print(f"  {label:<44} " + "  ".join(cells))


def main(argv: list[str]) -> int:
    """Print the four parts."""
    monthly, cleaned, noaa = (
        read(argv[1], "monthly means"),
        read(argv[2], "cleaned daily"),
        read(argv[3], "NOAA daily"),
    )
    m, c, n = used(monthly), used(cleaned), used(noaa)
    regions = sorted({row["region"] for row in monthly + cleaned + noaa})

    print(
        "1. Agreement between kinds of station data (bias from the first less bias from the second)"
    )
    agreement("cleaned daily less monthly means", c, m, regions)
    agreement("NOAA daily less monthly means", n, m, regions)
    agreement("NOAA daily less cleaned daily", n, c, regions)

    better = {**c, **m}
    print("\nNOAA daily less the better kind at the same station, by country")
    print(f"  {'country':<26} {'stations':>8} {'median':>7}")
    doubtful = set()
    for country in sorted({row["country"] for row in n.values()}):
        gaps = np.array(
            [
                float(n[key]["bias"]) - float(better[key]["bias"])
                for key in n.keys() & better.keys()
                if n[key]["country"] == country
            ]
        )
        if gaps.size == 0:
            continue
        flag = ""
        if gaps.size >= MIN_PAIRS and abs(np.median(gaps)) > MAX_GAP:
            doubtful.add(country)
            flag = "  NOAA daily not used alone"
        print(f"  {country:<26} {gaps.size:>8} {np.median(gaps):>+7.2f}{flag}")

    combined = list(m.values())
    combined += [row for key, row in c.items() if key not in m]
    noaa_only = [row for key, row in n.items() if key not in m and key not in c]
    left_out = [row for row in noaa_only if row["country"] in doubtful]
    combined += [row for row in noaa_only if row["country"] not in doubtful]
    counts = {
        kind: sum(row["kind"] == kind for row in combined)
        for kind in ("monthly means", "cleaned daily", "NOAA daily")
    }
    print(
        f"\n2. Every station once: {len(combined)} stations. {counts['monthly means']} from "
        f"monthly means, {counts['cleaned daily']} from cleaned daily maxima, "
        f"{counts['NOAA daily']} from NOAA daily maxima. Left out: {len(left_out)} stations "
        f"with NOAA daily data only in {', '.join(sorted(doubtful)) or 'no country'}."
    )

    rng = np.random.default_rng(SEED)
    print(
        f"\n3. {'region':<10} {'stations':>8} {'squares':>8} {'median':>7} {'95% interval':>16} "
        f"{'by country':>11} {'within 1':>9} {'above +2':>9} {'below -2':>9}"
    )
    for region in [*regions, "all"]:
        group = [row for row in combined if region in ("all", row["region"])]
        values = bias(group)
        low, high = square_interval(group, rng)
        print(
            f"   {region:<10} {values.size:>8} {len({row['square'] for row in group}):>8} "
            f"{np.median(values):>+7.2f} {f'{low:+.2f} to {high:+.2f}':>16} "
            f"{once_per(group, 'country'):>+11.2f} {(np.abs(values) <= 1).mean():>9.0%} "
            f"{(values > 2).mean():>9.0%} {(values < -2).mean():>9.0%}"
        )
    print(
        f"\n   {'country':<26} {'stations':>8} {'median':>7} {'95% interval':>16} "
        f"{'lowest':>7} {'highest':>8}"
    )
    for country in sorted({row["country"] for row in combined}):
        group = [row for row in combined if row["country"] == country]
        values = bias(group)
        span = ""
        if values.size >= MIN_PAIRS:
            span = "{:+.2f} to {:+.2f}".format(*square_interval(group, rng))
        print(
            f"   {country:<26} {values.size:>8} {np.median(values):>+7.2f} {span:>16} "
            f"{values.min():>+7.2f} {values.max():>+8.2f}"
        )

    if "height_diff_m" in combined[0]:
        print("\n4. Regional medians under other choices (stations in brackets)")
        print(f"  {'':<44} " + "  ".join(f"{region:>12}" for region in [*regions, "all"]))
        medians("as in part 3", combined, regions)
        known = [row for row in combined if row["height_diff_m"] != ""]
        near = [row for row in known if abs(float(row["height_diff_m"])) <= NEAR_HEIGHT]
        medians(f"station within {NEAR_HEIGHT:.0f} m of its cell's height", near, regions)
        medians("no sea nearby", [row for row in combined if row["sea_nearby"] != "True"], regions)
        for rate in LAPSE_RATES:
            adjusted = [
                {**row, "bias": str(float(row["bias"]) - rate * float(row["height_diff_m"]) / 1000)}
                for row in known
            ]
            medians(f"adjusted for height at {rate} degC per km", adjusted, regions)
        chosen = {row["key"]: row["kind"] for row in combined}
        every = [
            row
            for row in monthly + cleaned + noaa
            if row["enough"] == "True"
            and chosen.get(row["key"], "") in ("", row["kind"])
            and row["key"]
            and not (row["kind"] == "NOAA daily" and row["country"] in doubtful)
        ]
        seen: dict[str, Row] = {}
        for row in every:
            seen.setdefault(row["key"], row)
        medians("without the day-to-day agreement rule", list(seen.values()), regions)

    if len(argv) > 4:
        columns = [
            "station",
            "key",
            "name",
            "country",
            "region",
            "lat",
            "lon",
            "height_m",
            "bias",
            "kind",
            "used",
        ]
        with Path(argv[4]).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(combined)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
