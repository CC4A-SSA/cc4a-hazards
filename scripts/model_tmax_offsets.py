"""Compare ways of estimating the offset of the temperature source away from stations.

Usage::

    uv run --with scikit-learn python scripts/model_tmax_offsets.py COVARIATES.csv [OUT.csv]

``COVARIATES.csv`` is the station table written by ``station_covariates.py``: the offset
of CHIRTS-ERA5 at each station (``bias``, source less station, 2015 to 2024, degC) and
values describing the station's cell.

Each method is judged on stations it did not see, three ways:

- *random*: ten folds of stations drawn at random. Neighbours of a test station stay in
  training, so this flatters methods that copy nearby stations;
- *blocks*: ten folds of 3 by 3 degree squares, so a test station's close neighbours are
  held out with it. This is closer to estimating a cell far from any station;
- *countries*: each country held out in turn, with all its stations.

The methods:

- ``none``: no correction, offset 0;
- ``idw``: the inverse-distance-weighted mean of training stations within 300 km,
  else 0;
- ``linear``: ridge regression on the cell's values;
- ``linear+idw``: ridge regression, then its errors at training stations spread by
  ``idw`` (a simple regression-kriging);
- ``trees``: gradient-boosted trees on the cell's values;
- ``trees+idw``: trees, then their errors spread by ``idw``;
- ``linear+krige``: ridge regression, then its errors spread by a Gaussian process
  (kriging) whose range and noise are fitted to the training errors. Unlike the others
  it also gives a standard error for each estimate, and the share of test stations whose
  error falls within 1.96 standard errors is printed (95 % if the errors are honest).

It prints the typical error (root mean square), the mean absolute error, and the share
of stations within 1 degC, for all stations and for East Africa, Kenya and Namibia;
then, for the block folds, the error by distance to the nearest training station; and
which values the trees lean on. With a second argument it writes each station's
estimate under each method and scheme.
"""

from __future__ import annotations

import csv
import sys
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.inspection import permutation_importance
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold, KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 20261124
FOLDS = 10
BLOCK = 3.0
RADIUS_KM = 300.0
EARTH_KM = 6371.0
FEATURES = (
    "lat",
    "lon",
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
    "log_coast_km",
)
GROUPS = (("all", None), ("East", "region"), ("Kenya", "country"), ("Namibia", "country"))

Array = NDArray[np.float64]
Fit = Callable[[Array, Array, Array, Array, Array], Array]


def distances(a: Array, b: Array) -> Array:
    """Return great-circle distances in km between points given as (lat, lon) degrees."""
    la, lo = np.radians(a[:, 0])[:, None], np.radians(a[:, 1])[:, None]
    lb, lob = np.radians(b[:, 0])[None, :], np.radians(b[:, 1])[None, :]
    cos = np.sin(la) * np.sin(lb) + np.cos(la) * np.cos(lb) * np.cos(lo - lob)
    return EARTH_KM * np.arccos(np.clip(cos, -1, 1))


def idw(train_xy: Array, train_y: Array, test_xy: Array) -> Array:
    """Spread values from training stations to test points, 0 beyond the radius."""
    d = distances(test_xy, train_xy)
    w = np.where(d < RADIUS_KM, 1 / np.maximum(d, 1.0) ** 2, 0.0)
    total = w.sum(axis=1)
    return np.divide(w @ train_y, total, out=np.zeros(len(test_xy)), where=total > 0)


def ridge() -> object:
    """Return a ridge regression on standardised values."""
    return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20)))


def trees() -> HistGradientBoostingRegressor:
    """Return small gradient-boosted trees."""
    return HistGradientBoostingRegressor(
        max_iter=300, learning_rate=0.05, max_depth=3, min_samples_leaf=10, random_state=SEED
    )


def with_residuals(make: Callable[[], object]) -> Fit:
    """Return a method that fits ``make`` and spreads its training errors by distance."""

    def fit(x: Array, y: Array, xy: Array, test_x: Array, test_xy: Array) -> Array:
        model = make()
        model.fit(x, y)  # type: ignore[attr-defined]
        errors = y - model.predict(x)  # type: ignore[attr-defined]
        return model.predict(test_x) + idw(xy, errors, test_xy)  # type: ignore[attr-defined, no-any-return]

    return fit


def unit_vectors(xy: Array) -> Array:
    """Return points on a sphere of the Earth's radius, in km, for (lat, lon) degrees."""
    lat, lon = np.radians(xy[:, 0]), np.radians(xy[:, 1])
    return EARTH_KM * np.column_stack(
        [np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
    )


STANDARD_ERRORS: dict[str, Array] = {}
"""The standard error of each ``linear+krige`` estimate, by scheme, filled as it runs."""


def krige(x: Array, y: Array, xy: Array, test_x: Array, test_xy: Array) -> Array:
    """Fit a ridge regression, krige its errors, and keep the standard errors."""
    model = ridge()
    model.fit(x, y)  # type: ignore[attr-defined]
    errors = y - model.predict(x)  # type: ignore[attr-defined]
    kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(
        length_scale=200.0, length_scale_bounds=(10.0, 3000.0), nu=1.5
    ) + WhiteKernel(0.5, (1e-3, 1e1))
    gp = GaussianProcessRegressor(kernel, normalize_y=False, random_state=SEED)
    gp.fit(unit_vectors(xy), errors)
    mean, sd = gp.predict(unit_vectors(test_xy), return_std=True)
    LAST_SD[0] = sd
    return model.predict(test_x) + mean  # type: ignore[attr-defined, no-any-return]


LAST_SD: list[Array] = [np.zeros(0)]


def plain(make: Callable[[], object]) -> Fit:
    """Return a method that fits ``make``."""

    def fit(x: Array, y: Array, xy: Array, test_x: Array, test_xy: Array) -> Array:
        del xy, test_xy
        model = make()
        model.fit(x, y)  # type: ignore[attr-defined]
        return model.predict(test_x)  # type: ignore[attr-defined, no-any-return]

    return fit


METHODS: dict[str, Fit] = {
    "none": lambda x, y, xy, tx, txy: np.zeros(len(tx)),
    "idw": lambda x, y, xy, tx, txy: idw(xy, y, txy),
    "linear": plain(ridge),
    "linear+idw": with_residuals(ridge),
    "trees": plain(trees),
    "trees+idw": with_residuals(trees),
    "linear+krige": krige,
}


def read(path: str) -> list[dict[str, str]]:
    """Read the station table and add the log of the coast distance."""
    with Path(path).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["log_coast_km"] = str(np.log1p(float(row["coast_km"])))
    return rows


def folds(rows: list[dict[str, str]], scheme: str) -> list[tuple[Array, Array]]:
    """Return train and test indices for one scheme."""
    index = np.arange(len(rows))
    if scheme == "random":
        return list(KFold(FOLDS, shuffle=True, random_state=SEED).split(index))
    if scheme == "blocks":
        keys = [
            f"{np.floor(float(r['lat']) / BLOCK):.0f},{np.floor(float(r['lon']) / BLOCK):.0f}"
            for r in rows
        ]
    else:
        keys = [r["country"] for r in rows]
    groups = np.unique(keys, return_inverse=True)[1]
    splits = FOLDS if scheme == "blocks" else len(set(keys))
    return list(GroupKFold(splits).split(index, groups=groups))


def score(error: Array) -> str:
    """Return RMSE, MAE and the share within 1 degC."""
    rmse = np.sqrt(np.mean(error**2))
    return f"{rmse:5.2f} {np.mean(np.abs(error)):5.2f} {np.mean(np.abs(error) <= 1):4.0%}"


def main(argv: list[str]) -> int:
    """Run every method under every scheme and print the scores."""
    rows = read(argv[1])
    x = np.array([[float(r[f]) for f in FEATURES] for r in rows])
    y = np.array([float(r["bias"]) for r in rows])
    xy = x[:, :2]
    estimates: dict[tuple[str, str], Array] = {}
    nearest: dict[str, Array] = {}
    for scheme in ("random", "blocks", "countries"):
        near = np.zeros(len(rows))
        for train, test in folds(rows, scheme):
            near[test] = distances(xy[test], xy[train]).min(axis=1)
            for name, fit in METHODS.items():
                out = estimates.setdefault((scheme, name), np.zeros(len(rows)))
                out[test] = fit(x[train], y[train], xy[train], x[test], xy[test])
                if name == "linear+krige":
                    se = STANDARD_ERRORS.setdefault(scheme, np.zeros(len(rows)))
                    se[test] = LAST_SD[0]
        nearest[scheme] = near

    print(f"{len(rows)} stations. Error = estimate less measured offset, degC.")
    print("Each cell: RMSE, MAE, share within 1 degC.\n")
    masks = {
        label: np.array([key is None or r[key] == label for r in rows]) for label, key in GROUPS
    }
    header = "  ".join(f"{label} ({mask.sum()})".center(16) for label, mask in masks.items())
    for scheme in ("random", "blocks", "countries"):
        print(f"{scheme:<12} {header}")
        for name in METHODS:
            error = estimates[(scheme, name)] - y
            print(f"  {name:<10} " + "  ".join(score(error[m]) for m in masks.values()))
        print()

    print("linear+krige: share of stations within 1.96 standard errors, median standard error")
    for scheme, se in STANDARD_ERRORS.items():
        error = estimates[(scheme, "linear+krige")] - y
        print(
            f"  {scheme:<10} "
            + "  ".join(
                f"{np.mean(np.abs(error[m]) <= 1.96 * se[m]):4.0%} {np.median(se[m]):5.2f}".center(
                    16
                )
                for m in masks.values()
            )
        )
    print()

    print("Blocks: RMSE by distance to the nearest training station")
    bins = [0, 50, 100, 200, 400, 5000]
    print(f"  {'km':<10} " + " ".join(f"{a}-{b}".rjust(10) for a, b in pairwise(bins)))
    counts = np.histogram(nearest["blocks"], bins)[0]
    print(f"  {'stations':<10} " + " ".join(f"{c:>10}" for c in counts))
    for name in METHODS:
        error = estimates[("blocks", name)] - y
        cells = []
        for a, b in pairwise(bins):
            pick = (nearest["blocks"] >= a) & (nearest["blocks"] < b)
            cells.append(f"{np.sqrt(np.mean(error[pick] ** 2)):>10.2f}" if pick.any() else " " * 10)
        print(f"  {name:<10} " + " ".join(cells))

    model = trees().fit(x, y)
    importance = permutation_importance(model, x, y, n_repeats=20, random_state=SEED)
    order = np.argsort(-importance.importances_mean)
    print("\nWhat the trees lean on (rise in squared error when a value is shuffled, all data)")
    for i in order:
        print(f"  {FEATURES[i]:<14} {importance.importances_mean[i]:6.3f}")

    if len(argv) > 2:
        names = [f"{s}_{m}" for s, m in estimates]
        with Path(argv[2]).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["station", "name", "country", "region", "lat", "lon", "bias", *names])
            for i, r in enumerate(rows):
                writer.writerow(
                    [
                        r["station"],
                        r["name"],
                        r["country"],
                        r["region"],
                        r["lat"],
                        r["lon"],
                        r["bias"],
                    ]
                    + [round(float(v[i]), 3) for v in estimates.values()]
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
