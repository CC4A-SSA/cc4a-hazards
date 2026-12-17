"""Test whether the correction of the temperature source should differ by calendar month.

Usage::

    uv run --with scikit-learn python scripts/monthly_offset_tests.py COVARIATES.csv MONTHS.csv

``MONTHS.csv`` holds the station and the source side by side for each month
(``tmax_offset_months.py``); ``COVARIATES.csv`` the values describing each station's
cell (``station_covariates.py``). The offset is source less station, degC.

Two tests.

1. *Does a station's monthly pattern repeat from one set of years to another?* At each
   station, a correction is worked out from the odd years and judged on the even years,
   and the other way round: one shift for the whole year, or one shift per calendar
   month. If the pattern over the months were only noise, the monthly shifts would do
   worse on the other years than the single one. Also printed: how well the pattern
   from the odd years matches the pattern from the even years (correlation over the
   twelve months), and how large the pattern is.
2. *Can the monthly pattern be mapped?* At stations with every calendar month, the
   offset of each month is estimated from other stations, holding out 3 by 3 degree
   squares as in ``model_tmax_offsets.py``:

   - ``none``: no correction;
   - ``annual``: regression-kriging of the yearly offset, the same in every month;
   - ``annual+months``: that, plus each month's departure from the yearly offset,
     kriged on its own;
   - ``per month``: regression-kriging of each month's offset on its own.

   The error is over all held-out station-months.

3. *Does the monthly pattern follow the source's own seasonal cycle?* If the offset
   were larger in the hot months, say, the pattern could be estimated anywhere from the
   source alone. Printed: the correlation, over stations and months, between a month's
   departure from the station's yearly offset and the source's departure from its own
   yearly mean in that month.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from model_tmax_offsets import FEATURES, folds, ridge, unit_vectors
from numpy.typing import NDArray
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

SEED = 20261124
MIN_YEARS_PER_HALF = 2
MIN_YEARS_PER_MONTH = 3
GROUPS = (("all", None), ("East", "region"), ("Kenya", "country"), ("Namibia", "country"))

Array = NDArray[np.float64]


def read_months(path: str) -> dict[str, dict[tuple[int, int], float]]:
    """Return the offset of each (year, month), by station."""
    out: dict[str, dict[tuple[int, int], float]] = defaultdict(dict)
    with Path(path).open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            offset = float(row["source_tmax"]) - float(row["station_tmax"])
            out[row["station"]][(int(row["year"]), int(row["month"]))] = offset
    return out


def by_month(offsets: dict[tuple[int, int], float], keep: set[int]) -> dict[int, list[float]]:
    """Return the offsets of the years kept, by calendar month."""
    out: dict[int, list[float]] = defaultdict(list)
    for (year, month), value in offsets.items():
        if year % 2 in keep:
            out[month].append(value)
    return out


def temporal_test(
    months: dict[str, dict[tuple[int, int], float]], info: dict[str, dict[str, str]]
) -> None:
    """Print test 1."""
    results = []
    for station, offsets in months.items():
        halves = [by_month(offsets, {0}), by_month(offsets, {1})]
        if not all(
            len(half.get(m, [])) >= MIN_YEARS_PER_HALF for half in halves for m in range(1, 13)
        ):
            continue
        errors: dict[str, list[float]] = defaultdict(list)
        patterns = []
        for train, test in ((halves[0], halves[1]), (halves[1], halves[0])):
            monthly = {m: float(np.mean(train[m])) for m in range(1, 13)}
            annual = float(np.mean(list(monthly.values())))
            patterns.append(np.array([monthly[m] - annual for m in range(1, 13)]))
            for m in range(1, 13):
                for value in test[m]:
                    errors["none"].append(value)
                    errors["annual"].append(value - annual)
                    errors["monthly"].append(value - monthly[m])
        whole = by_month(offsets, {0, 1})
        means = np.array([np.mean(whole[m]) for m in range(1, 13)])
        results.append(
            {
                "station": station,
                **{k: float(np.sqrt(np.mean(np.square(v)))) for k, v in errors.items()},
                "agreement": float(np.corrcoef(patterns[0], patterns[1])[0, 1]),
                "size": float(means.std()),
                "region": info.get(station, {}).get("region", ""),
                "country": info.get(station, {}).get("country", ""),
            }
        )
    print(
        f"1. At each station, a correction from odd years judged on even years and the other "
        f"way round ({len(results)} stations with every month at least {MIN_YEARS_PER_HALF} "
        "times in each half)."
    )
    print(
        "   Medians over stations: RMSE of monthly offsets after correction (none, one "
        "shift, a shift per month), share of stations where the monthly shifts do better,"
    )
    print(
        "   correlation of the monthly pattern between the halves, and size of the pattern "
        "(standard deviation over the months)."
    )
    print(
        f"   {'group':<10} {'stations':>8} {'none':>6} {'annual':>7} {'monthly':>8} "
        f"{'monthly better':>15} {'agreement':>10} {'size':>6}"
    )
    regions = sorted({r["region"] for r in results if r["region"]})
    for label, key in [("all", None), *[(r, "region") for r in regions], ("Kenya", "country")]:
        pick = [r for r in results if key is None or r[key] == label]
        if not pick:
            continue

        def med(name: str, rows: list[dict[str, object]] = pick) -> float:
            return float(np.median([float(str(r[name])) for r in rows]))

        better = np.mean([float(str(r["monthly"])) < float(str(r["annual"])) for r in pick])
        print(
            f"   {label:<10} {len(pick):>8} {med('none'):>6.2f} {med('annual'):>7.2f} "
            f"{med('monthly'):>8.2f} {better:>15.0%} {med('agreement'):>10.2f} {med('size'):>6.2f}"
        )


def regression_krige(x: Array, y: Array, xy: Array, test_x: Array, test_xy: Array) -> Array:
    """Ridge regression on the cell's values, then kriging of its errors."""
    model = ridge()
    model.fit(x, y)  # type: ignore[attr-defined]
    return model.predict(test_x) + krige(xy, y - model.predict(x), test_xy)  # type: ignore[attr-defined, no-any-return]


def krige(xy: Array, values: Array, test_xy: Array) -> Array:
    """Krige values with mean zero, a Matern covariance and a noise term fitted to them."""
    kernel = ConstantKernel(1.0, (1e-3, 1e2)) * Matern(
        length_scale=200.0, length_scale_bounds=(10.0, 3000.0), nu=1.5
    ) + WhiteKernel(0.5, (1e-3, 1e1))
    gp = GaussianProcessRegressor(kernel, random_state=SEED)
    gp.fit(unit_vectors(xy), values)
    return gp.predict(unit_vectors(test_xy))  # type: ignore[no-any-return]


def spatial_test(
    months: dict[str, dict[tuple[int, int], float]], covariates: list[dict[str, str]]
) -> None:
    """Print test 2."""
    rows, targets = [], []
    for row in covariates:
        whole = by_month(months.get(row["station"], {}), {0, 1})
        if all(len(whole.get(m, [])) >= MIN_YEARS_PER_MONTH for m in range(1, 13)):
            rows.append(row)
            targets.append([np.mean(whole[m]) for m in range(1, 13)])
    o = np.array(targets)
    annual = o.mean(axis=1)
    departures = o - annual[:, None]
    x = np.array([[float(r[f]) for f in FEATURES] for r in rows])
    xy = x[:, :2]
    estimates = {
        name: np.zeros_like(o) for name in ("none", "annual", "annual+months", "per month")
    }
    for train, test in folds(rows, "blocks"):
        base = regression_krige(x[train], annual[train], xy[train], x[test], xy[test])
        estimates["annual"][test] = base[:, None]
        for m in range(12):
            estimates["annual+months"][test, m] = base + krige(
                xy[train], departures[train, m], xy[test]
            )
            estimates["per month"][test, m] = regression_krige(
                x[train], o[train, m], xy[train], x[test], xy[test]
            )
    print(
        f"\n2. Estimating each month's offset at stations left out in 3 by 3 degree squares "
        f"({len(rows)} stations with every month in at least {MIN_YEARS_PER_MONTH} years)."
    )
    print("   RMSE over held-out station-months, degC (stations in brackets).")
    masks = {
        label: np.array([key is None or r[key] == label for r in rows]) for label, key in GROUPS
    }
    print(f"   {'method':<15} " + " ".join(f"{f'{k} ({v.sum()})':>14}" for k, v in masks.items()))
    for name, estimate in estimates.items():
        error = estimate - o
        cells = [
            f"{np.sqrt(np.mean(error[m] ** 2)):>14.2f}" if m.any() else f"{'-':>14}"
            for m in masks.values()
        ]
        print(f"   {name:<15} " + " ".join(cells))
    size = departures.std(axis=1)
    print(
        f"   Size of the monthly pattern at these stations (standard deviation over the "
        f"months): median {np.median(size):.2f}, quartiles {np.percentile(size, 25):.2f} and "
        f"{np.percentile(size, 75):.2f}."
    )


def cycle_test(path: str, months: dict[str, dict[tuple[int, int], float]]) -> None:
    """Print test 3."""
    source: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    with Path(path).open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            source[row["station"]][int(row["month"])].append(float(row["source_tmax"]))
    offset_parts, cycle_parts = [], []
    for station, offsets in months.items():
        whole = by_month(offsets, {0, 1})
        if not all(len(whole.get(m, [])) >= MIN_YEARS_PER_MONTH for m in range(1, 13)):
            continue
        o = np.array([np.mean(whole[m]) for m in range(1, 13)])
        s = np.array([np.mean(source[station][m]) for m in range(1, 13)])
        offset_parts.append(o - o.mean())
        cycle_parts.append(s - s.mean())
    d, s = np.concatenate(offset_parts), np.concatenate(cycle_parts)
    slope = np.polyfit(s, d, 1)[0]
    print(
        f"\n3. Monthly pattern against the source's seasonal cycle, {len(offset_parts)} "
        f"stations: correlation {np.corrcoef(d, s)[0, 1]:+.2f}, slope {slope:+.3f} degC "
        "of offset per degC of the source's seasonal departure."
    )


def main(argv: list[str]) -> int:
    """Run both tests."""
    with Path(argv[1]).open(encoding="utf-8") as handle:
        covariates = list(csv.DictReader(handle))
    for row in covariates:
        row["log_coast_km"] = str(np.log1p(float(row["coast_km"])))
    info = {row["station"]: row for row in covariates}
    months = read_months(argv[2])
    temporal_test(months, info)
    spatial_test(months, covariates)
    cycle_test(argv[2], months)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
