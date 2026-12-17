"""Robustness of the cycle-length test (decision 0029, test 1).

Usage::

    uv run python scripts/zone_test_robust.py SITE_ZONES.csv ZONES.zarr OUT.csv

``SITE_ZONES.csv`` is ``zone_test.py``'s output; ``ZONES.zarr`` the ``zones`` stage's. Two
checks on ``zone_test.py``'s result, with the same held-out rule (each dataset
estimated from the other datasets' median in its zone, where the zone holds at least 10
season-sites from at least 3 datasets, else the crop's median):

1. **Each dataset counted once.** ``zone_schemes.held_out`` weights every season-site
   alike, so a dataset with 1,221 cowpea season-sites sets most of cowpea's score. Here the
   mean absolute error is also given with each dataset's season-sites weighted so that every
   dataset counts the same.
2. **Band edges moved.** The warmth bands (15, 20, 25 degC) are shifted by -1 and +1 degC
   together, to see whether the gain hangs on where an edge falls.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import xarray as xr

MIN_SITES, MIN_DATASETS, MIN_CROP, MIN_CROP_DATASETS = 10, 3, 30, 4
FIXED = {"cowpea", "groundnut", "soybean", "rice"}


def errors(rows: list[dict[str, str]], key: str | None) -> tuple[np.ndarray, np.ndarray]:
    """Absolute errors and owner dataset of each season-site, held out by dataset."""
    days = np.array([float(r["days"]) for r in rows])
    owner = np.array([r["dataset_id"] for r in rows])
    zone = np.array([r[key] if key else "" for r in rows])
    err = np.empty(days.size)
    for d in np.unique(owner):
        test, train = owner == d, owner != d
        for z in np.unique(zone[test]):
            pool = train & (zone == z)
            if pool.sum() < MIN_SITES or np.unique(owner[pool]).size < MIN_DATASETS:
                pool = train
            idx = test & (zone == z)
            err[idx] = np.abs(days[idx] - np.median(days[pool]))
    return err, owner


def main(argv: list[str]) -> int:
    sites_path, zones_path, out = Path(argv[1]), Path(argv[2]), Path(argv[3])
    with sites_path.open(encoding="utf-8") as h:
        sites = list(csv.DictReader(h))
    v = xr.open_zarr(zones_path)
    lat = xr.DataArray([float(s["lat"]) for s in sites], dims="s")
    lon = xr.DataArray([float(s["lon"]) for s in sites], dims="s")
    t = v.gdd0.sel(lat=lat, lon=lon, method="nearest").values / 365.25
    for shift in (-1, 0, 1):
        edges = np.array([15, 20, 25]) + shift
        for s, ti in zip(sites, t, strict=True):
            s[f"thermal4{shift:+d}"] = str(int(np.searchsorted(edges, ti, side="left")) + 1)
    schemes = [
        None,
        "koppen",
        "thermal4-1",
        "thermal4+0",
        "thermal4+1",
        "thermal_moisture",
        "cc4a32",
        "gyga",
        "aez_fao",
        "modality",
    ]
    results = []
    for scheme in schemes:
        for label, crops in (("all crops", None), ("fixed-days crops", FIXED)):
            e_all, w_site, w_set = [], [], []
            for crop in sorted({s["crop"] for s in sites}):
                if crops and crop not in crops:
                    continue
                rows = [s for s in sites if s["crop"] == crop]
                owners = {r["dataset_id"] for r in rows}
                if len(rows) < MIN_CROP or len(owners) < MIN_CROP_DATASETS:
                    continue
                err, owner = errors(rows, scheme)
                counts = {d: (owner == d).sum() for d in owners}
                e_all.append(err)
                w_site.append(np.ones(err.size))
                # every dataset of every crop counts the same
                w_set.append(np.array([1 / counts[o] for o in owner]))
            e, ws, wd = (np.concatenate(x) for x in (e_all, w_site, w_set))
            results.append(
                {
                    "scheme": scheme or "none",
                    "crops": label,
                    "mae_by_season_site": round(float(np.average(e, weights=ws)), 1),
                    "mae_by_dataset": round(float(np.average(e, weights=wd)), 1),
                }
            )
    with out.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)
    for r in results:
        print(
            f"{r['scheme']:<18} {r['crops']:<17} sites {r['mae_by_season_site']:>5}  "
            f"datasets {r['mae_by_dataset']:>5}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
