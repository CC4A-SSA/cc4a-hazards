"""Held-out test of the CC4A zones on the trial medians of cycle length (decision 0029, test 1).

Usage::

    uv run python scripts/zone_test.py SITE_LAYERS.csv ZONES.zarr OUT

``SITE_LAYERS.csv`` is ``zone_layers_test.py``'s ``site_layers.csv``: the pooled ERA and
CAROB season-sites with the published layers read at each (decision 0028). ``ZONES.zarr``
is the output of the ``zones`` stage; each season-site takes the zones of the cell it falls
in. The test and the rule are ``zone_schemes.held_out``: each dataset's season-sites are
estimated from the other datasets' median in the same zone where that zone holds at least
10 of their season-sites from at least 3 datasets, else from the crop's median; scored as
mean absolute error in days. Writes ``site_zones.csv``, ``held_out.csv`` (by crop and
scheme) and ``summary.csv``.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import xarray as xr
from zone_schemes import held_out

FIXED_DAYS = {"cowpea", "groundnut", "soybean", "rice"}
"""Crops on fixed days from trial medians (decisions 0013, 0028)."""
KEEP = ["koppen", "aridity", "gaez33"]
"""Published-layer schemes carried over from decision 0028 for comparison."""
SCHEMES = ["gyga", "cc4a32", "thermal_moisture", "thermal4", "moisture4", "modality", "aez_fao"]
COMBINED = ["koppen x modality", "koppen x moisture4"]


def main(argv: list[str]) -> int:
    sites_path, zones_path, out = Path(argv[1]), Path(argv[2]), Path(argv[3])
    out.mkdir(parents=True, exist_ok=True)
    with sites_path.open(encoding="utf-8") as handle:
        sites = list(csv.DictReader(handle))
    z = xr.open_zarr(zones_path, mask_and_scale=False)
    lat = xr.DataArray([float(s["lat"]) for s in sites], dims="site")
    lon = xr.DataArray([float(s["lon"]) for s in sites], dims="site")
    names = [s for s in SCHEMES if s != "thermal_moisture"]
    picked = z[names].sel(lat=lat, lon=lon, method="nearest").compute()
    kept: list[dict[str, object]] = []
    fields = ("source", "crop", "lat", "lon", "days", "country", "month", "dataset_id", *KEEP)
    for i, s in enumerate(sites):
        row: dict[str, object] = {k: s[k] for k in fields}
        codes = {name: int(picked[name].values[i]) for name in names}
        if min(codes.values()) <= 0:
            continue
        row |= {name: str(v) for name, v in codes.items()}
        row["thermal_moisture"] = str(codes["thermal4"] * 10 + codes["moisture4"])
        row["koppen x modality"] = f"{row['koppen']}, {row['modality']}"
        row["koppen x moisture4"] = f"{row['koppen']}, {row['moisture4']}"
        kept.append(row)
    print(
        f"season-sites with all published layers: {len(sites)}; with a CC4A zone too: {len(kept)}"
    )
    with (out / "site_zones.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(kept[0]))
        writer.writeheader()
        writer.writerows(kept)
    methods = [*KEEP, *SCHEMES, *COMBINED]
    held_out(kept, methods, out, thermal=False)

    with (out / "held_out.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    summary = []
    for method in ["none", *methods]:
        mine = [r for r in rows if r["method"] == method]
        for label, part in (
            ("all crops", mine),
            ("fixed-days crops", [r for r in mine if r["crop"] in FIXED_DAYS]),
        ):
            w = np.array([float(r["season_sites"]) for r in part])
            e = np.array([float(r["mean_abs_error_days"]) for r in part])
            fb = np.array([float(r["fallback_share"]) for r in part])
            summary.append(
                {
                    "method": method,
                    "crops": label,
                    "season_sites": int(w.sum()),
                    "mean_abs_error_days": round(float(np.average(e, weights=w)), 1),
                    "fallback_share": round(float(np.average(fb, weights=w)), 3),
                }
            )
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    for r in summary:
        print(
            f"  {r['method']:<20} {r['crops']:<17} {r['mean_abs_error_days']:>5}  "
            f"fallback {float(str(r['fallback_share'])):.0%}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
