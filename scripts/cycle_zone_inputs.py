"""Make the two inputs of the calendar's trial medians by zone (decision 0028).

Usage::

    uv run python scripts/cycle_zone_inputs.py SCHEME SITES.csv GRID OUT_DIR

``SCHEME`` names the zones; two are known:

- ``thermal4``, the CC4A warmth bands (Pete, 16 Dec 2026: "Switch to warmth"): growing
  degree days above 0 degC a year over 1991 to 2020, as a mean daily temperature, below
  15, 15 to 20, 20 to 25, and 25 degC or more (codes 1 to 4). Defined and built by the
  CC4A zones work (`cc4a-zones`, its decision 0001); this script reads that work's
  outputs and does not compute the bands again. ``SITES.csv`` is its
  ``data/zones/test/site_zones.csv`` (column ``thermal4``) and ``GRID`` its
  ``data/zones/classes.zarr`` (variable ``thermal4``).
- ``koppen``, Köppen-Geiger 1991-2020 (Beck et al. 2023, corrected 2026), used from
  15 to 16 Dec 2026: ``SITES.csv`` from ``zone_layers_test.py`` (column
  ``koppen_code``) and ``GRID`` the 1 km GeoTIFF, put on the 0.05 degree grid by the
  class most of its pixels hold (``gdalwarp -r mode``; GDAL must be on the path).

Writes ``cycle_length_zones_<SCHEME>.csv``: for each crop of ``CROPS``, one row per zone
with season-sites and one for the crop over all of sub-Saharan Africa (``zone`` 0), with
the median planting-to-harvest days, the season-sites and datasets behind it, and
``passes`` (1 where the zone holds at least 10 season-sites from at least 3 datasets;
the Africa row always passes where it has data); and ``zones_<SCHEME>_0p05.npz``: the
zone of every 0.05 degree cell (0 for none), with the grid's west and north edges and
spacing. Both go under ``inputs/`` in the data root, named with their SHA-256 in the
run settings (``cycle_zones``). The table holds medians from internal ERA rows, so it
is not kept in git.
"""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr

CROPS = ("cowpea", "groundnut", "soybean", "rice")
MIN_SITES = 10
MIN_DATASETS = 3
RES = 0.05
KOPPEN_BOX = (-20.0, -36.0, 55.0, 38.0)
"""West, south, east, north of the Köppen-Geiger grid, on the 0.05 degree lines of the sources."""
THERMAL4 = {1: "below 15 C", 2: "15 to 20 C", 3: "20 to 25 C", 4: "25 C or more"}
SCHEMES = {"thermal4": ("thermal4", None), "koppen": ("koppen_code", "koppen")}
"""For each scheme, the site column holding the zone code and the one holding its name."""


def table(rows: list[dict[str, str]], scheme: str) -> list[dict[str, object]]:
    code_column, name_column = SCHEMES[scheme]
    out: list[dict[str, object]] = []
    for crop in CROPS:
        mine = [r for r in rows if r["crop"] == crop and int(float(r[code_column] or 0)) > 0]
        groups: dict[int, list[dict[str, str]]] = {0: mine}
        for r in mine:
            groups.setdefault(int(float(r[code_column])), []).append(r)
        for zone in sorted(groups):
            part = groups[zone]
            if not part:
                continue
            sets = {r["dataset_id"] for r in part}
            if zone == 0:
                name = "all"
            elif name_column:
                name = part[0][name_column]
            else:
                name = THERMAL4[zone]
            out.append(
                {
                    "crop": crop,
                    "zone": zone,
                    "zone_name": name,
                    "median_days": statistics.median(float(r["days"]) for r in part),
                    "season_sites": len(part),
                    "datasets": len(sets),
                    "passes": int(
                        zone == 0 or (len(part) >= MIN_SITES and len(sets) >= MIN_DATASETS)
                    ),
                }
            )
    return out


def koppen_grid(tif: Path) -> dict[str, np.ndarray]:
    west, south, east, north = KOPPEN_BOX
    with tempfile.TemporaryDirectory() as scratch:
        raw = Path(scratch) / "zones.img"
        subprocess.run(
            ["gdalwarp", "-q", "-r", "mode", "-tr", str(RES), str(RES),
             "-te", str(west), str(south), str(east), str(north),
             "-of", "ENVI", "-ot", "Byte", str(tif), str(raw)],
            check=True,
        )  # fmt: skip
        info = json.loads(
            subprocess.run(["gdalinfo", "-json", str(raw)], check=True, capture_output=True).stdout
        )
        cols, rows = info["size"]
        codes = np.fromfile(raw, dtype=np.uint8).reshape(rows, cols)
        transform = info["geoTransform"]
    if not (np.isclose(transform[0], west) and np.isclose(transform[3], north)):
        raise SystemExit(f"grid edges {transform[0]}, {transform[3]} are not {west}, {north}")
    return {"codes": codes, "west": np.array(west), "north": np.array(north), "res": np.array(RES)}


def zarr_grid(store: Path, variable: str) -> dict[str, np.ndarray]:
    ds = xr.open_zarr(store)
    lats, lons = ds.lat.values, ds.lon.values
    res = float(lons[1] - lons[0])
    if abs(res - RES) > 1e-9 or not (np.diff(lats) < 0).all():
        raise SystemExit(f"{store}: not a north-to-south grid of {RES} degrees")
    codes = np.asarray(ds[variable].values)
    if codes.min() < 0 or codes.max() > 255:
        raise SystemExit(f"{store}: {variable} codes outside 0 to 255")
    return {
        "codes": codes.astype(np.uint8),
        "west": np.array(round(float(lons[0]) - res / 2, 9)),
        "north": np.array(round(float(lats[0]) + res / 2, 9)),
        "res": np.array(res),
    }


def main(argv: list[str]) -> int:
    scheme, sites, grid_source, out = argv[1], Path(argv[2]), Path(argv[3]), Path(argv[4])
    if scheme not in SCHEMES:
        raise SystemExit(f"unknown scheme {scheme}; known: {', '.join(SCHEMES)}")
    out.mkdir(parents=True, exist_ok=True)
    with sites.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    made = table(rows, scheme)
    path = out / f"cycle_length_zones_{scheme}.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(made[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(made)
    grid = zarr_grid(grid_source, scheme) if scheme == "thermal4" else koppen_grid(grid_source)
    zones = out / f"zones_{scheme}_0p05.npz"
    np.savez_compressed(zones, **grid)
    for p in (path, zones):
        print(p.name, hashlib.sha256(p.read_bytes()).hexdigest())
    for r in made:
        print(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
