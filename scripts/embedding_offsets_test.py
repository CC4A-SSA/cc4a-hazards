r"""Test whether SatCLIP embeddings help estimate the offset of the temperature source.

Usage::

    uv run --with scikit-learn python scripts/embedding_offsets_test.py \\
        COVARIATES.csv EMBEDDINGS.csv [EMBEDDINGS.csv ...]

The model of decision 0010 (regression on values describing each cell, then kriging of
what the regression leaves) is fitted with three sets of values: the cell values of
``station_covariates.py`` alone; the embeddings alone (``satclip_embeddings.py``); and
both. Embeddings enter either all 256 at once, or as their first 16 principal
components; scaling and components are fitted on the training stations only. Each is
judged on stations held out at random, in 3 by 3 degree squares, and by country, as in
``model_tmax_offsets.py``. It prints the root mean square error, degC.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from model_tmax_offsets import FEATURES, folds, read
from monthly_offset_tests import krige
from numpy.typing import NDArray
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

COMPONENTS = 16
GROUPS = (("all", None), ("East", "region"), ("Kenya", "country"), ("Namibia", "country"))

Array = NDArray[np.float64]


def model(n_cov: int, n_emb: int, reduce: bool) -> object:
    """Return a ridge regression on cell values and embeddings, embeddings reduced or not."""
    parts = []
    if n_cov:
        parts.append(("cov", StandardScaler(), list(range(n_cov))))
    if n_emb:
        emb = (
            make_pipeline(StandardScaler(), PCA(COMPONENTS), StandardScaler())
            if reduce
            else StandardScaler()
        )
        parts.append(("emb", emb, list(range(n_cov, n_cov + n_emb))))
    return make_pipeline(ColumnTransformer(parts), RidgeCV(alphas=np.logspace(-2, 4, 25)))


def main(argv: list[str]) -> int:
    """Run the comparison."""
    rows = read(argv[1])
    y = np.array([float(r["bias"]) for r in rows])
    cov = np.array([[float(r[f]) for f in FEATURES] for r in rows])
    xy = cov[:, :2]
    masks = {
        label: np.array([key is None or r[key] == label for r in rows]) for label, key in GROUPS
    }
    sets: dict[str, tuple[Array, int, int, bool]] = {"cell values": (cov, cov.shape[1], 0, False)}
    for path in argv[2:]:
        with Path(path).open(encoding="utf-8") as handle:
            table = {r["station"]: r for r in csv.DictReader(handle)}
        columns = [c for c in next(iter(table.values())) if c.startswith("emb_")]
        emb = np.array([[float(table[r["station"]][c]) for c in columns] for r in rows])
        name = Path(path).stem
        n = emb.shape[1]
        sets[f"{name} all"] = (emb, 0, n, False)
        sets[f"{name} {COMPONENTS} comp."] = (emb, 0, n, True)
        sets[f"values + {name} all"] = (np.hstack([cov, emb]), cov.shape[1], n, False)
        sets[f"values + {name} {COMPONENTS} comp."] = (np.hstack([cov, emb]), cov.shape[1], n, True)

    print(f"{len(rows)} stations. RMSE of the estimated offset at held-out stations, degC.")
    print("Regression only | regression + kriging, for each group.\n")
    for scheme in ("random", "blocks", "countries"):
        splits = folds(rows, scheme)
        print(f"{scheme:<34} " + " ".join(f"{k:>13}" for k in masks))
        for name, (x, n_cov, n_emb, reduce) in sets.items():
            plain, kriged = np.zeros(len(y)), np.zeros(len(y))
            for train, test in splits:
                m = model(n_cov, n_emb, reduce)
                m.fit(x[train], y[train])  # type: ignore[attr-defined]
                plain[test] = m.predict(x[test])  # type: ignore[attr-defined]
                errors = y[train] - m.predict(x[train])  # type: ignore[attr-defined]
                kriged[test] = plain[test] + krige(xy[train], errors, xy[test])
            cells = [
                f"{np.sqrt(np.mean((plain - y)[k] ** 2)):5.2f} |"
                f"{np.sqrt(np.mean((kriged - y)[k] ** 2)):5.2f}"
                for k in masks.values()
            ]
            print(f"  {name:<32} " + " ".join(f"{c:>13}" for c in cells))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
