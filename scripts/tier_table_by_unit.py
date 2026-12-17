r"""Aggregate per-cell heat tiers to HarvestStat admin units, one row per unit, crop and year.

Usage::

    uv run --with geopandas --with pyogrio python -I scripts/tier_table_by_unit.py \\
        CENTRAL.npz BOUNDARIES OUT.csv [--plus PLUS.npz] [--minus MINUS.npz]

``CENTRAL.npz`` (and the optional ``PLUS.npz`` and ``MINUS.npz``, the runs with the
temperature offset moved by one standard error either way) are written by
``heat_tier_change.py --onset --cell-tiers``: each cell's tier in every season year,
under the old and the new thresholds, its degree days, and the crop's physical area.
``BOUNDARIES`` is the HarvestStat Africa v1.2 boundary file (GeoPackage, or GeoParquet);
it is read as data only.

**Rule.** A unit's tier in a year is the crop-area-weighted modal tier of the cells
whose centres lie in it and that had a season that year (ties go to the higher tier).
``dd_new`` is the crop-area-weighted mean of the cells' degree days above the new
moderate threshold. ``share_with_season`` is the share of the unit's crop area where a
season began that year; where it is 0 the tiers are left empty. The year is the season
year: the year in which the season began (in the Sahel, also the harvest year).

Columns: ``fnid``, ``crop``, ``year``, ``season_name``, ``tier_old``, ``tier_new``,
``tier_new_plus_se``, ``tier_new_minus_se``, ``dd_new``, ``crop_area_ha``,
``share_with_season``, ``cells``, ``unit_share_in_box``: the share of the unit's area
inside the run's box. A unit cut by the box is summarised over the part inside it only.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from numpy.typing import NDArray

LEVELS = ("none", "moderate", "severe", "extreme")
CROPS = ("pearl_millet", "sorghum")


def modal(levels: NDArray[np.int8], weight: NDArray[np.float64]) -> str:
    """Return the crop-area-weighted modal tier of cells with a season, or '' if none."""
    ok = levels >= 0
    if not ok.any() or weight[ok].sum() == 0:
        return ""
    totals = np.bincount(levels[ok].astype(int), weights=weight[ok], minlength=4)
    best = np.flatnonzero(totals == totals.max())[-1]
    return LEVELS[int(best)]


def main(argv: list[str]) -> int:
    """Write the table."""
    parser = argparse.ArgumentParser(prog="tier_table_by_unit.py")
    parser.add_argument("central", type=Path)
    parser.add_argument("boundaries", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--plus", type=Path, default=None)
    parser.add_argument("--minus", type=Path, default=None)
    args = parser.parse_args(argv[1:])
    central = np.load(args.central)
    plus = np.load(args.plus) if args.plus else None
    minus = np.load(args.minus) if args.minus else None
    first_year = int(central["first_year"])
    if args.boundaries.suffix == ".parquet":
        units = gpd.read_parquet(args.boundaries)
    else:
        units = gpd.read_file(args.boundaries)
    key = next((c for c in units.columns if c.lower() == "fnid"), None)
    if key is None:
        raise SystemExit(f"no fnid column in {args.boundaries}: {list(units.columns)}")
    units = units[[key, units.geometry.name]].rename(columns={key: "fnid"}).to_crs("EPSG:4326")
    cells = gpd.GeoDataFrame(
        {"cell": np.arange(central["lat"].size)},
        geometry=gpd.points_from_xy(central["lon"], central["lat"]),
        crs="EPSG:4326",
    )
    joined = gpd.sjoin(cells, units, predicate="within", how="inner")
    # The run's box can cut a unit; say how much of each unit lies inside it.
    half = 0.025
    box = shapely.box(
        float(central["lon"].min()) - half,
        float(central["lat"].min()) - half,
        float(central["lon"].max()) + half,
        float(central["lat"].max()) + half,
    )
    inside = dict(
        zip(
            units["fnid"],
            (units.geometry.intersection(box).area / units.geometry.area).round(3),
            strict=True,
        )
    )
    members: dict[str, NDArray[np.int64]] = {
        fnid: group["cell"].to_numpy() for fnid, group in joined.groupby("fnid")
    }
    rows = []
    for crop in CROPS:
        if f"{crop}_level_new" not in central:
            continue
        weight = central[f"{crop}_weight"].astype(np.float64)
        old, new = central[f"{crop}_level_old"], central[f"{crop}_level_new"]
        dd = central[f"{crop}_dd_new"].astype(np.float64)
        for fnid, index in members.items():
            index = index[weight[index] > 0]
            if index.size == 0:
                continue
            w = weight[index]
            for i in range(new.shape[0]):
                has = new[i, index] >= 0
                if not (old[i, index] >= 0).any() and not has.any() and i == 0:
                    continue
                share = float(w[has].sum() / w.sum())
                row = {
                    "fnid": fnid,
                    "crop": crop,
                    "year": first_year + i,
                    "season_name": "main",
                    "tier_old": modal(old[i, index], w),
                    "tier_new": modal(new[i, index], w),
                    "tier_new_plus_se": modal(plus[f"{crop}_level_new"][i, index], w)
                    if plus is not None
                    else "",
                    "tier_new_minus_se": modal(minus[f"{crop}_level_new"][i, index], w)
                    if minus is not None
                    else "",
                    "dd_new": round(float(np.sum(w[has] * dd[i, index][has]) / w[has].sum()), 2)
                    if has.any()
                    else "",
                    "crop_area_ha": round(float(w.sum()), 1),
                    "share_with_season": round(share, 3),
                    "cells": int(index.size),
                    "unit_share_in_box": float(inside[fnid]),
                }
                rows.append(row)
    rows = [r for r in rows if r["share_with_season"] > 0 or r["tier_old"]]
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["fnid"])
        writer.writeheader()
        writer.writerows(rows)
    units_used = len({r["fnid"] for r in rows})
    print(f"{len(rows)} rows, {units_used} admin units, written to {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
