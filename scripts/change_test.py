"""Compare the CC4A zones with the earlier editions (decision 0029, test 2).

Usage::

    uv run python scripts/change_test.py ZONES.zarr HC_AEZ8.tif GAEZ_AEZ33.tif CROP_AREA.tif OUT

- ``ZONES.zarr``: the ``zones`` stage's output, with ``zone_countries`` set (its ``country``
  layer keeps Africa south of the Sahara and names each country);
- ``HC_AEZ8.tif``: HarvestChoice AEZ8 r2.0 (5', values 0 to 8; 0 is both "Humid" and the
  background, so only cells inside the country mask are read);
- ``GAEZ_AEZ33.tif``: FAO GAEZ v5 AEZ, 33 classes (about 10 km);
- ``CROP_AREA.tif``: crop physical area in hectares (MapSPAM), summed into each 0.05 cell.

Each layer is put on the zones' 0.05 degree grid with ``gdalwarp`` (nearest for classes,
sum for area). The test proposed in decision 0028 and accepted by Pete on 16 Dec 2026 ("Accept"):
substantial if at least 10 % of crop area changes class, or any class gains or loses at
least 25 % of its crop area. Reported by crop area and by land cells, for all of Africa
south of the Sahara and by country. Writes ``summary.json``, ``classes.csv``,
``confusion.csv``, ``countries.csv`` and ``gaez_crosstab.csv``.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr

HC = [
    "warm humid",
    "warm sub-humid",
    "warm semi-arid",
    "warm arid",
    "subtropical",
    "cool humid",
    "cool sub-humid",
    "cool semi-arid",
    "cool arid",
]
"""HarvestChoice AEZ8 values 0 to 8 (its 'Trp. Hld.' = tropical highland = cool)."""
# GAEZ v5 AEZ33 mapped to the same nine classes where it can be; None where it is not a
# climate class or has no counterpart.
GAEZ_TO_HC: dict[int, int | None] = {
    1: 2,
    2: 1,
    3: 0,  # tropics lowland semi-arid, sub-humid, humid -> warm
    4: 7,
    5: 6,
    6: 5,  # tropics highland -> cool
    **dict.fromkeys(range(7, 16), 4),  # sub-tropics -> subtropical
    29: 3,  # desert/arid climate -> arid (warm)
}


def on_grid(src: Path, z: xr.Dataset, method: str, dtype: str, tmp: Path) -> np.ndarray:
    lon, lat = z.lon.values, z.lat.values
    res = float(round(lon[1] - lon[0], 6))
    west, east = lon[0] - res / 2, lon[-1] + res / 2
    south, north = lat[-1] - res / 2, lat[0] + res / 2
    out = tmp / f"{src.stem}-{method}.bin"
    subprocess.run(
        [
            "gdalwarp",
            "-q",
            "-overwrite",
            "-of",
            "ENVI",
            "-ot",
            dtype,
            "-r",
            method,
            "-te",
            str(west),
            str(south),
            str(east),
            str(north),
            "-tr",
            str(res),
            str(res),
            "-dstnodata",
            "-1",
            str(src),
            str(out),
        ],
        check=True,
    )
    kind = {"Int16": np.int16, "Float32": np.float32}[dtype]
    return np.fromfile(out, dtype=kind).reshape(lat.size, lon.size)


def compare(mine: np.ndarray, old: np.ndarray, weight: np.ndarray, ok: np.ndarray) -> dict:
    w = np.where(ok, weight, 0.0)
    changed = ok & (mine != old)
    by_class = []
    for k, name in enumerate(HC):
        a_old, a_new = w[old == k].sum(), w[mine == k].sum()
        by_class.append(
            {
                "class": name,
                "old": a_old,
                "new": a_new,
                "change_pct": (a_new - a_old) / a_old * 100 if a_old > 0 else None,
            }
        )
    big = [
        c
        for c in by_class
        if c["change_pct"] is not None and abs(c["change_pct"]) >= 25 and c["old"] >= 0.01 * w.sum()
    ]
    return {
        "share_changed": float(w[changed].sum() / w.sum()),
        "classes": by_class,
        "classes_moving_25pct": [c["class"] for c in big],
    }


def main(argv: list[str]) -> int:
    zones_path, hc_tif, gaez_tif, crop_tif, out = (Path(a) for a in argv[1:6])
    out.mkdir(parents=True, exist_ok=True)
    z = xr.open_zarr(zones_path, mask_and_scale=False).load()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        hc = on_grid(hc_tif, z, "near", "Int16", tmp)
        gaez = on_grid(gaez_tif, z, "near", "Int16", tmp)
        # "sum" splits each source cell's hectares between the finer target cells by
        # overlap, so the total is kept (219.8 of MapSPAM's 219.9 Mha in the box).
        crop = on_grid(crop_tif, z, "sum", "Float32", tmp)
    crop = np.where(crop > 0, crop, 0.0)
    mine = z.aez_fao.values.astype(int) - 1  # back to HarvestChoice's values
    country = z.country.values.astype(int)
    ok = (mine >= 0) & (hc >= 0) & (hc <= 8) & (country > 0)
    land = np.ones_like(crop)

    result = {
        "cells_compared": int(ok.sum()),
        "crop_area_mha": float(crop[ok].sum() / 1e6),
        "by_crop_area": compare(mine, hc, crop, ok),
        "by_land": compare(mine, hc, land, ok),
    }
    t = result["by_crop_area"]
    result["substantial_by_proposed_test"] = bool(
        t["share_changed"] >= 0.10 or t["classes_moving_25pct"]
    )

    conf = np.zeros((9, 9))
    np.add.at(conf, (hc[ok], mine[ok]), crop[ok])
    with (out / "confusion.csv").open("w", newline="", encoding="utf-8") as h:
        wr = csv.writer(h)
        wr.writerow(["HarvestChoice \\ CC4A (crop area, kha)", *HC])
        for k, name in enumerate(HC):
            wr.writerow([name, *[round(v / 1e3, 1) for v in conf[k]]])

    with (out / "classes.csv").open("w", newline="", encoding="utf-8") as h:
        wr = csv.writer(h)
        wr.writerow(
            [
                "class",
                "crop_area_old_kha",
                "crop_area_new_kha",
                "crop_change_pct",
                "land_old_cells",
                "land_new_cells",
                "land_change_pct",
            ]
        )
        for a, b in zip(
            result["by_crop_area"]["classes"], result["by_land"]["classes"], strict=True
        ):
            wr.writerow(
                [
                    a["class"],
                    round(a["old"] / 1e3, 1),
                    round(a["new"] / 1e3, 1),
                    None if a["change_pct"] is None else round(a["change_pct"], 1),
                    int(b["old"]),
                    int(b["new"]),
                    None if b["change_pct"] is None else round(b["change_pct"], 1),
                ]
            )

    iso3 = str(z.country.attrs["iso3"]).split()
    rows = []
    for cid in sorted(set(country[ok].tolist())):
        sel = ok & (country == cid)
        area = crop[sel].sum()
        rows.append(
            {
                "iso3": iso3[cid - 1],
                "crop_area_kha": round(area / 1e3, 1),
                "crop_share_changed": round(float(crop[sel & (mine != hc)].sum() / area), 3)
                if area > 0
                else None,
                "land_share_changed": round(float((sel & (mine != hc)).sum() / sel.sum()), 3),
            }
        )
    with (out / "countries.csv").open("w", newline="", encoding="utf-8") as h:
        wr = csv.DictWriter(h, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    # GAEZ v5: same nine classes where a mapping exists; cool and warm arid pooled as arid.
    g = np.full(gaez.shape, -1)
    for k, v in GAEZ_TO_HC.items():
        if v is not None:
            g[gaez == k] = v
    pooled = lambda a: np.where(a == 8, 3, a)  # noqa: E731
    okg = (mine >= 0) & (g >= 0) & (country > 0)
    w = np.where(okg, crop, 0.0)
    result["gaez_v5"] = {
        "crop_area_mappable_share": float(
            crop[okg].sum() / crop[(mine >= 0) & (country > 0)].sum()
        ),
        "share_changed": float(w[pooled(mine) != pooled(g)].sum() / w.sum()),
        "harvestchoice_vs_gaez_share_changed": float(
            np.where(okg & ok, crop, 0)[pooled(hc) != pooled(g)].sum()
            / np.where(okg & ok, crop, 0).sum()
        ),
    }
    ct = np.zeros((34, 9))
    okc = (mine >= 0) & (gaez > 0) & (gaez <= 33) & (country > 0)
    np.add.at(ct, (gaez[okc], mine[okc]), crop[okc])
    with (out / "gaez_crosstab.csv").open("w", newline="", encoding="utf-8") as h:
        wr = csv.writer(h)
        wr.writerow(["GAEZ v5 AEZ33 \\ CC4A (crop area, kha)", *HC])
        for k in range(1, 34):
            if ct[k].sum() > 0:
                wr.writerow([k, *[round(v / 1e3, 1) for v in ct[k]]])

    (out / "summary.json").write_text(json.dumps(result, indent=2, default=float), encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k not in ("by_land",)}, indent=1, default=float
        )[:3000]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
