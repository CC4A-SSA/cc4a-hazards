"""Compare the two candidate layers for the Hub: rebuilt GYGA zones and the CC4A 32 zones (0029).

Usage::

    uv run python scripts/compare_layers.py ZONES.zarr CROP_AREA.tif SITE_ZONES.csv OUT

Pete, 16 Dec 2026, asked for "a comparison of the two first" (decision 0029). Measures, on the
804,222 cells of Africa south of the Sahara, crop area from MapSPAM 2020 (physical, all crops):

1. **Spread of cropland over classes**: zones present; zones holding half, 80 % and 90 % of the
   crop area; the effective number of zones (exp of the Shannon entropy of the crop shares);
   share in the largest zone.
2. **Homogeneity within zones**: for degree days, aridity and the growing period, the share of
   their crop-area-weighted variance that lies between zones (higher: zones more uniform
   inside), and the weighted mean of the within-zone standard deviation. For cycle length at the
   trial season-sites, the share of the variance of log days between zones, per crop, within
   zones that hold at least 10 season-sites.
3. **Stability under shifted class limits**: every limit of a layer moved together, down and
   then up (warmth limits by 1 degC of mean temperature, 365.25 degree days; aridity limits by
   10 % of their value; seasonality limits by 10 %; the rainy-season threshold of the harmonic
   ratio from 1 to 0.9 and 1.1, keeping as one season the cells the onset stage found without
   two distinct seasons); share of crop area that changes zone.
4. **Patchiness**: share of cells whose zone differs from at least one of their four neighbours.
5. **Zones usable for trial medians**: crop-zone pairs that hold at least 10 season-sites from at
   least 3 datasets (the 10-and-3 rule), and the share of season-sites in them.

The held-out cycle-length test itself is ``zone_test.py``.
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

from cc4a_hazards.zone_layers import GYGA_AI, GYGA_GDD, GYGA_TS_C, UNEP_AI, classify
from cc4a_hazards.zones import WARMTH_BANDS_C, YEAR_DAYS

DAYS = YEAR_DAYS
THERMAL_C = WARMTH_BANDS_C

LAYERS = ("gyga", "cc4a32")


def codes(
    v: dict[str, np.ndarray], layer: str, t_shift: float = 0, rel: float = 1, hr: float = 1.0
) -> np.ndarray:
    """Zone codes of a layer, with its limits moved: degC, relative factor, harmonic ratio."""
    if layer == "gyga":
        g = classify(v["gdd0"], [b + t_shift * DAYS for b in GYGA_GDD])
        a = classify(v["aridity"], [b * rel for b in GYGA_AI])
        s = classify(v["tseason_c"], [b * rel for b in GYGA_TS_C])
        return g * 1000 + (a - 1) * 100 + s
    t = classify(v["gdd0"] / DAYS, [b + t_shift for b in THERMAL_C])
    m = classify(v["aridity"], [b * rel for b in UNEP_AI])
    # The onset stage counts a cell as one season where the ratio is above 1 but the mean
    # cycle has fewer than two rising and falling spells ("lost"); kept as one season here.
    # Cells that a shifted threshold newly makes two-season are not checked for that.
    lost = (v["regime"] == 1) & (v["harmonic_ratio"] > 1)
    two = (v["regime"] > 0) & (v["harmonic_ratio"] > hr) & ~lost
    return t * 100 + m * 10 + np.where(two, 2, 1)


def spread(z: np.ndarray, w: np.ndarray) -> dict[str, float]:
    zones, inv = np.unique(z, return_inverse=True)
    area = np.bincount(inv, weights=w)
    share = np.sort(area / area.sum())[::-1]
    cum = np.cumsum(share)
    p = share[share > 0]
    return {
        "zones_present": int(zones.size),
        "zones_with_1pct_crop": int((share >= 0.01).sum()),
        "zones_for_50pct_crop": int(np.searchsorted(cum, 0.5) + 1),
        "zones_for_80pct_crop": int(np.searchsorted(cum, 0.8) + 1),
        "zones_for_90pct_crop": int(np.searchsorted(cum, 0.9) + 1),
        "effective_zones": round(float(np.exp(-(p * np.log(p)).sum())), 1),
        "largest_zone_crop_share": round(float(share[0]), 3),
    }


def homogeneity(z: np.ndarray, x: np.ndarray, w: np.ndarray) -> dict[str, float]:
    ok = np.isfinite(x) & (w > 0)
    z, x, w = z[ok], x[ok], w[ok]
    _, inv = np.unique(z, return_inverse=True)
    wz = np.bincount(inv, weights=w)
    mz = np.bincount(inv, weights=w * x) / wz
    mean = np.average(x, weights=w)
    total = np.average((x - mean) ** 2, weights=w)
    within_var = np.bincount(inv, weights=w * (x - mz[inv]) ** 2) / wz
    return {
        "between_share": round(float(1 - np.average(within_var, weights=wz) / total), 3),
        "mean_within_sd": round(float(np.average(np.sqrt(within_var), weights=wz)), 3),
    }


def patchiness(z: np.ndarray, ok: np.ndarray) -> float:
    diff = np.zeros(z.shape, bool)
    for dz in ((0, 1), (1, 0)):
        a = z[: z.shape[0] - dz[0], : z.shape[1] - dz[1]]
        b = z[dz[0] :, dz[1] :]
        both = ok[: z.shape[0] - dz[0], : z.shape[1] - dz[1]] & ok[dz[0] :, dz[1] :]
        d = (a != b) & both
        diff[: z.shape[0] - dz[0], : z.shape[1] - dz[1]] |= d
        diff[dz[0] :, dz[1] :] |= d
    return round(float(diff[ok].mean()), 3)


def site_measures(sites: list[dict[str, str]], layer: str) -> dict[str, float]:
    shares, weights, pairs, passing, in_passing = [], [], 0, 0, 0
    for crop in sorted({s["crop"] for s in sites}):
        part = [s for s in sites if s["crop"] == crop]
        groups: dict[str, list[dict[str, str]]] = {}
        for s in part:
            groups.setdefault(s[layer], []).append(s)
        pairs += len(groups)
        for rows in groups.values():
            if len(rows) >= 10 and len({r["dataset_id"] for r in rows}) >= 3:
                passing += 1
                in_passing += len(rows)
        big = [g for g in groups.values() if len(g) >= 10]
        if len(big) < 2:
            continue
        logd = [np.log([float(r["days"]) for r in g]) for g in big]
        allv = np.concatenate(logd)
        total = ((allv - allv.mean()) ** 2).sum()
        within = sum(((g - g.mean()) ** 2).sum() for g in logd)
        if total > 0:
            shares.append(1 - within / total)
            weights.append(allv.size)
    return {
        "cycle_length_between_share": round(float(np.average(shares, weights=weights)), 3),
        "crop_zone_pairs": pairs,
        "pairs_passing_10_and_3": passing,
        "season_sites_in_passing_pairs": round(in_passing / len(sites), 3),
    }


def main(argv: list[str]) -> int:
    zones_path, crop_tif, sites_path, out = (Path(a) for a in argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    var = xr.open_zarr(zones_path, mask_and_scale=False).load()
    cls = var
    lon, lat = cls.lon.values, cls.lat.values
    res = float(round(lon[1] - lon[0], 6))
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "crop.bin"
        subprocess.run(
            [
                "gdalwarp",
                "-q",
                "-of",
                "ENVI",
                "-ot",
                "Float32",
                "-r",
                "sum",
                "-te",
                str(lon[0] - res / 2),
                str(lat[-1] - res / 2),
                str(lon[-1] + res / 2),
                str(lat[0] + res / 2),
                "-tr",
                str(res),
                str(res),
                "-dstnodata",
                "-1",
                str(crop_tif),
                str(raw),
            ],
            check=True,
        )
        crop = np.fromfile(raw, dtype=np.float32).reshape(lat.size, lon.size)
    crop = np.where(crop > 0, crop, 0.0)
    ok = (cls.gyga.values > 0) & (cls.country.values > 0)
    v = {
        k: var[k].values[ok]
        for k in ("gdd0", "aridity", "tseason_c", "lgp_days", "regime", "harmonic_ratio")
    }
    w = crop[ok]
    with sites_path.open(encoding="utf-8") as h:
        sites = list(csv.DictReader(h))

    result: dict[str, dict[str, object]] = {}
    for layer in LAYERS:
        # The stage classes values before they are stored as 32-bit floats; recomputed from
        # the stored values, a few cells that lie on a class limit can differ. The stage's
        # codes are used throughout; the moved limits are compared with the recomputed codes,
        # so both sides of that comparison have the same precision.
        base = cls[layer].values[ok].astype(np.int64)
        again = codes(v, layer)
        r: dict[str, object] = {"cells_on_a_limit": int((again != base).sum())}
        r["spread"] = spread(base, w)
        r["homogeneity"] = {k: homogeneity(base, v[k], w) for k in ("gdd0", "aridity", "lgp_days")}
        moved = {}
        for label, kw in (
            ("warmth -1 degC", {"t_shift": -1}),
            ("warmth +1 degC", {"t_shift": 1}),
            ("dryness and seasonality -10 %", {"rel": 0.9}),
            ("dryness and seasonality +10 %", {"rel": 1.1}),
            ("rainy seasons ratio 0.9", {"hr": 0.9}),
            ("rainy seasons ratio 1.1", {"hr": 1.1}),
        ):
            if layer == "gyga" and "hr" in kw:
                continue
            moved[label] = round(float(w[codes(v, layer, **kw) != again].sum() / w.sum()), 3)
        r["crop_share_changing_zone"] = moved
        full = np.zeros(ok.shape, dtype=np.int32)
        full[ok] = base
        r["patchiness"] = patchiness(full, ok)
        r["sites"] = site_measures(sites, layer)
        result[layer] = r
    (out / "compare.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
