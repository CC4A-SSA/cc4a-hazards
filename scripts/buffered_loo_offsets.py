"""Judge the offset models one station at a time, leaving out everything near it.

Usage::

    uv run --with scikit-learn python scripts/buffered_loo_offsets.py COVARIATES.csv [OUT.csv]

A companion to ``model_tmax_offsets.py``, which holds out stations by fold. Here each
station is estimated in turn from all stations farther from it than an exclusion
radius; with a radius of 0 that is plain leave-one-out. Raising the radius shows how
the error grows as a cell gets farther from the nearest station, without the grid of
squares that the fold test imposes. This is the buffered leave-one-out of the
spatial cross-validation literature (Roberts et al. 2017).

It prints the root mean square error by radius, for all stations and for East Africa,
Kenya and Namibia, and, for regression-kriging, the share of stations within 1.96
standard errors.

With a second argument it also writes, for plain leave-one-out, each station's offset,
what the other stations estimate there, the standard error, and the standardised
difference ``z``. This is the neighbour check of station quality control done the way
the guidance asks: a station is compared with other stations, never with the gridded
product it is meant to test. A large ``z`` flags a station for a look; it does not
remove it.
"""

from __future__ import annotations

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from model_tmax_offsets import FEATURES, distances, idw, read, ridge, unit_vectors
from numpy.typing import NDArray
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

RADII_KM = (0, 50, 100, 200, 400)
METHODS = ("none", "idw", "linear", "linear+krige")
GROUPS = (("all", None), ("East", "region"), ("Kenya", "country"), ("Namibia", "country"))
SEED = 20261124
WORKERS = 8

Array = NDArray[np.float64]


def one(job: tuple[Array, Array, Array, Array, int]) -> tuple[list[float], float]:
    """Estimate one station from the stations kept; return estimates and a standard error."""
    x, y, xy, keep, i = job
    tx, txy = x[i : i + 1], xy[i : i + 1]
    out = [0.0, float(idw(xy[keep], y[keep], txy)[0])]
    model = ridge()
    model.fit(x[keep], y[keep])  # type: ignore[attr-defined]
    out.append(float(model.predict(tx)[0]))  # type: ignore[attr-defined]
    errors = y[keep] - model.predict(x[keep])  # type: ignore[attr-defined]
    kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(
        length_scale=200.0, length_scale_bounds=(10.0, 3000.0), nu=1.5
    ) + WhiteKernel(0.5, (1e-3, 1e1))
    gp = GaussianProcessRegressor(kernel, random_state=SEED).fit(unit_vectors(xy[keep]), errors)
    mean, sd = gp.predict(unit_vectors(txy), return_std=True)
    out.append(out[2] + float(mean[0]))
    return out, float(sd[0])


def write_check(
    path: Path, rows: list[dict[str, str]], y: Array, estimate: Array, sd: Array
) -> None:
    """Write the neighbour check, largest standardised difference first."""
    z = (y - estimate) / sd
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["station", "name", "country", "kind", "offset", "neighbours", "se", "z"])
        for i in np.argsort(-np.abs(z)):
            r = rows[i]
            writer.writerow(
                [
                    r["station"],
                    r["name"],
                    r["country"],
                    r["kind"],
                    y[i],
                    round(float(estimate[i]), 2),
                    round(float(sd[i]), 2),
                    round(float(z[i]), 2),
                ]
            )


def main(argv: list[str]) -> int:
    """Run the test and print the scores."""
    rows = read(argv[1])
    x = np.array([[float(r[f]) for f in FEATURES] for r in rows])
    y = np.array([float(r["bias"]) for r in rows])
    xy = x[:, :2]
    d = distances(xy, xy)
    masks = {
        label: np.array([key is None or r[key] == label for r in rows]) for label, key in GROUPS
    }
    print(f"{len(rows)} stations, each estimated from stations beyond the radius. RMSE, degC.")
    print(f"{'radius km':>9} {'method':<13} " + " ".join(f"{k:>8}" for k in masks))
    for radius in RADII_KM:
        jobs = [(x, y, xy, d[i] > radius, i) for i in range(len(rows))]
        with ProcessPoolExecutor(WORKERS) as pool:
            results = list(pool.map(one, jobs, chunksize=8))
        estimates = np.array([r[0] for r in results])
        sd = np.array([r[1] for r in results])
        for j, name in enumerate(METHODS):
            error = estimates[:, j] - y
            print(
                f"{radius:>9} {name:<13} "
                + " ".join(f"{np.sqrt(np.mean(error[m] ** 2)):>8.2f}" for m in masks.values())
            )
        error = estimates[:, 3] - y
        if radius == 0 and len(argv) > 2:
            write_check(Path(argv[2]), rows, y, estimates[:, 3], sd)
        print(
            f"{'':>9} {'within 1.96 se':<13} "
            + " ".join(f"{np.mean(np.abs(error[m]) <= 1.96 * sd[m]):>8.0%}" for m in masks.values())
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
