"""Compare zone schemes for the trial medians of cycle length (decision 0013, Pete's zones).

Usage::

    uv run python scripts/zone_schemes.py SITES.csv OUT_DIR RUN.yaml [RUN.yaml ...]

with ``CC4A_HAZARDS_DATA`` set to the data root.

``SITES.csv`` holds one row per season-site with at least ``crop``, ``lat``, ``lon`` and
``days`` (planting to harvest), as ``carob_cycle_lengths.py`` writes it; a ``source``
column, if present, is kept. Each run file names a box whose ``calendar`` and
``dekads`` stages have been built (their current outputs are read) and whose relief
tiles are in the cache (``tmax-offset`` or ``tmin-offset`` was run). Season-sites
outside every box are left out and counted.

Each season-site gets its cell's values, all from the pipeline's own stages:

- ``modality``: rainy seasons a year, 1 or 2 (``calendar``, after decision 0011);
- ``lgp_days``: days from the usual onset to the usual cessation, summed over the
  cell's seasons, a rainfall-only stand-in for the length of growing period;
- ``aridity``: yearly rainfall over Hargreaves reference evapotranspiration, 1991 to
  2020, from the dekadal cube (corrected temperatures);
- ``tmean_c``: yearly mean of the daily mean temperature, 1991 to 2020;
- ``height_m``: the cell's mean ground height from ETOPO 2022.

The schemes compared, each a way of putting a season-site in a zone:

- ``country`` (the baseline Pete asked to replace);
- ``aridity``: the UNEP classes (arid, semi-arid, dry subhumid, humid);
- ``modality``: one season or two;
- ``thermal``: mean temperature bands of 4 degC;
- ``altitude``: height bands of 500 m;
- ``aez``: warm or cool (mean temperature 20 degC) by moisture regime from the
  length of growing period (arid under 70 days, semi-arid 70 to 179, subhumid 180 to
  269, humid 270 or more), the eight classes of the HarvestChoice zones;
- ``thermal x modality`` and ``aridity x thermal``.

For each crop with enough season-sites and each scheme it reports: the share of the
variance of log cycle length between zones (higher groups better), the median
absolute deviation within zones in days, the number of zones, and how many of them,
and what share of season-sites, reach 10 season-sites. It writes the season-sites
with their values and zones (``site_zones.csv``) and the scores (``zone_scores.csv``).
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np
import xarray as xr

from cc4a_hazards import relief
from cc4a_hazards.config import load_run
from cc4a_hazards.grid import Grid
from cc4a_hazards.runner import output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.tmax_offset import ROUGH_DEG, relief_values

YEARS = (1991, 2020)
MIN_SITES = 10
MIN_ZONE_DATASETS = 3
"""A zone's median is used only with this many datasets behind it (decision 0028)."""
MIN_CROP = 30
MIN_DATASETS = 4
THERMAL_BASE = 10.0
"""Base of the degree days for the thermal-time test, degC."""
SOLAR = 0.0820
"""Solar constant, MJ per m2 per minute."""


def extraterrestrial(lat: float, doy: np.ndarray) -> np.ndarray:
    """Daily extraterrestrial radiation, mm of water a day (FAO-56, equation 21 over 2.45)."""
    phi = math.radians(lat)
    dr = 1 + 0.033 * np.cos(2 * math.pi * doy / 365)
    delta = 0.409 * np.sin(2 * math.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-math.tan(phi) * np.tan(delta), -1, 1))
    ra = (
        (24 * 60 / math.pi)
        * SOLAR
        * dr
        * (ws * math.sin(phi) * np.sin(delta) + math.cos(phi) * np.cos(delta) * np.sin(ws))
    )
    return np.asarray(ra / 2.45)


def cell_values(cfg_path: Path) -> tuple[Grid, dict[str, np.ndarray]]:
    cfg = load_run(cfg_path)
    cal = xr.open_zarr(output_dir(cfg, get_stage("calendar")) / "calendar.zarr")
    dek = xr.open_zarr(output_dir(cfg, get_stage("dekads")) / "dekads.zarr")
    dek = dek.sel(time=slice(f"{YEARS[0]}-01-01", f"{YEARS[1]}-12-31"))
    days = dek.rain_valid_days.where(dek.rain_valid_days > 0)
    tmax = dek.tmax_sum / dek.tmax_valid_days
    tmin = dek.tmin_sum / dek.tmin_valid_days
    tmean = (tmax + tmin) / 2
    doy = (dek.time.dt.dayofyear + 4).values
    lats = dek.lat.values
    ra = np.stack([extraterrestrial(float(lat), doy) for lat in lats], axis=1)
    ra_da = xr.DataArray(ra, dims=("time", "lat"), coords={"time": dek.time, "lat": dek.lat})
    pet = 0.0023 * ra_da * (tmean + 17.8) * np.sqrt(np.maximum(tmax - tmin, 0)) * days
    years = YEARS[1] - YEARS[0] + 1
    rain = dek.rain_sum.sum("time") / years
    aridity = rain / (pet.sum("time") / years)
    seasons = cal.seasons.values
    onset, cessation = cal.onset.values.astype(float), cal.cessation.values.astype(float)
    span = np.where((onset > -30000) & (cessation > -30000), (cessation - onset) % 365, 0)
    lgp = span.sum(axis=0)
    grid = cfg.grid()
    heights, zlats, zlons = relief.fetch(
        grid.south - ROUGH_DEG - relief.STEP,
        grid.north + ROUGH_DEG + relief.STEP,
        grid.west - ROUGH_DEG - relief.STEP,
        grid.east + ROUGH_DEG + relief.STEP,
        1,
    )
    la, lo = np.meshgrid(grid.lats(), grid.lons(), indexing="ij")
    height = relief_values(heights, zlats, zlons, la.ravel(), lo.ravel(), grid.res)
    dd = dek.degree_days.sel(base=THERMAL_BASE)
    rate = (dd.groupby("time.month").sum() / dek.tmax_valid_days.groupby("time.month").sum()).values
    monthly = {f"dd_rate_m{m + 1:02d}": rate[m] for m in range(12)}
    return grid, {
        **monthly,
        "modality": seasons,
        "lgp_days": lgp,
        "aridity": aridity.values,
        "tmean_c": tmean.mean("time").values,
        "height_m": height["cell_height_m"].reshape(la.shape),
    }


def zones(v: dict[str, float], country: str) -> dict[str, str]:
    ai, t, h, lgp, mod = (v[k] for k in ("aridity", "tmean_c", "height_m", "lgp_days", "modality"))
    arid = (
        "arid"
        if ai < 0.2
        else "semi-arid"
        if ai < 0.5
        else "dry subhumid"
        if ai < 0.65
        else "humid"
    )
    thermal = f"{int(t // 4) * 4}-{int(t // 4) * 4 + 4} C"
    moisture = (
        "arid" if lgp < 70 else "semi-arid" if lgp < 180 else "subhumid" if lgp < 270 else "humid"
    )
    warm = "warm" if t >= 20 else "cool"
    seasons = f"{int(mod)} season{'s' if mod != 1 else ''}"
    return {
        "country": country,
        "aridity": arid,
        "modality": seasons,
        "thermal": thermal,
        "altitude": f"{int(h // 500) * 500}-{int(h // 500) * 500 + 500} m",
        "aez": f"{warm} {moisture}",
        "thermal x modality": f"{thermal}, {seasons}",
        "aridity x thermal": f"{arid}, {thermal}",
    }


def score(days: np.ndarray, groups: list[str]) -> dict[str, float]:
    logd = np.log(days)
    names = sorted(set(groups))
    g = np.array(groups)
    total = ((logd - logd.mean()) ** 2).sum()
    within = sum(((logd[g == n] - logd[g == n].mean()) ** 2).sum() for n in names)
    mad = np.median(np.concatenate([np.abs(days[g == n] - np.median(days[g == n])) for n in names]))
    sizes = np.array([(g == n).sum() for n in names])
    big = sizes >= MIN_SITES
    return {
        "between_share": round(1 - within / total, 3) if total > 0 else float("nan"),
        "mad_within_days": round(float(mad), 1),
        "zones": len(names),
        "zones_with_10": int(big.sum()),
        "sites_in_zones_with_10": round(float(sizes[big].sum() / sizes.sum()), 3),
    }


def main(argv: list[str]) -> int:
    sites_path, out = Path(argv[1]), Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    boxes = [cell_values(Path(p)) for p in argv[3:]]
    with sites_path.open(encoding="utf-8") as handle:
        sites = list(csv.DictReader(handle))
    kept, outside = [], 0
    for s in sites:
        try:
            lat, lon = float(s["lat"]), float(s["lon"])
        except ValueError:
            outside += 1
            continue
        for grid, box in boxes:
            r = math.floor((grid.north - lat) / grid.res)
            c = math.floor((lon - grid.west) / grid.res)
            if 0 <= r < grid.nrows and 0 <= c < grid.ncols:
                v = {k: float(values[r, c]) for k, values in box.items()}
                if all(np.isfinite(list(v.values()))) and v["modality"] > 0:
                    kept.append({**s, **v, **zones(v, s.get("country", ""))})
                break
        else:
            outside += 1
    schemes = list(
        zones({"aridity": 1, "tmean_c": 20, "height_m": 0, "lgp_days": 100, "modality": 1}, "x")
    )
    with (out / "site_zones.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(kept[0]))
        writer.writeheader()
        writer.writerows(kept)
    rows = []
    crops = sorted({k["crop"] for k in kept})
    for crop in [*crops, "all crops"]:
        part = kept if crop == "all crops" else [k for k in kept if k["crop"] == crop]
        if len(part) < MIN_CROP:
            continue
        days = np.array([float(k["days"]) for k in part])
        for scheme in schemes:
            groups = [
                str(k[scheme]) if crop != "all crops" else f"{k['crop']}|{k[scheme]}" for k in part
            ]
            rows.append(
                {"crop": crop, "season_sites": len(part), "scheme": scheme, **score(days, groups)}
            )
    with (out / "zone_scores.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if all(k in kept[0] for k in ("dataset_id", "month")):
        held_out(kept, schemes, out)
    print(f"season-sites: {len(sites)}; in a box with values: {len(kept)}; outside: {outside}")
    for row in rows:
        print(row)
    return 0


def thermal_rate(site: dict[str, object]) -> float:
    """Mean degree days a day over the months a season-site spans, from its planting month."""
    month = str(site["month"])
    if len(month) < 7 or not month[5:7].isdigit():
        return float("nan")
    first = int(month[5:7]) - 1
    months = max(1, round(float(str(site["days"])) / 30.4))
    return float(
        np.mean([float(str(site[f"dd_rate_m{(first + k) % 12 + 1:02d}"])) for k in range(months)])
    )


def held_out(
    kept: list[dict[str, object]], schemes: list[str], out: Path, thermal: bool = True
) -> None:
    """Estimate each dataset's season-sites from the other datasets only.

    For a zone scheme the estimate is the median length of the other datasets'
    season-sites of the crop in the same zone, or of the crop as a whole where the zone
    has fewer than ``MIN_SITES`` of them or fewer than ``MIN_ZONE_DATASETS`` datasets. For
    thermal time it is their median degree days to harvest, turned into days at the
    season-site's own rate.
    """
    methods = ["none", *schemes, *(["thermal time"] if thermal else [])]
    rows = []
    crops = sorted({str(k["crop"]) for k in kept})
    for crop in crops:
        part = [k for k in kept if k["crop"] == crop]
        sets = sorted({str(k["dataset_id"]) for k in part})
        if len(part) < MIN_CROP or len(sets) < MIN_DATASETS:
            continue
        days = np.array([float(str(k["days"])) for k in part])
        rate = np.array([thermal_rate(k) if thermal else np.nan for k in part])
        owner = np.array([str(k["dataset_id"]) for k in part])
        for method in methods:
            errors, fallback = [], 0
            for dataset in sets:
                train, test = owner != dataset, owner == dataset
                for i in np.flatnonzero(test):
                    if method == "thermal time":
                        good = train & np.isfinite(rate) & (rate > 0.5)
                        if not np.isfinite(rate[i]) or rate[i] <= 0.5 or not good.any():
                            fallback += 1
                            guess = float(np.median(days[train]))
                        else:
                            guess = float(np.median(days[good] * rate[good])) / rate[i]
                    else:
                        pool = train
                        if method != "none":
                            same = np.array(
                                [part[j][method] == part[i][method] for j in range(len(part))]
                            )
                            enough = (train & same).sum() >= MIN_SITES
                            if enough and len(set(owner[train & same])) >= MIN_ZONE_DATASETS:
                                pool = train & same
                            else:
                                fallback += 1
                        guess = float(np.median(days[pool]))
                    errors.append(abs(days[i] - guess))
            rows.append(
                {
                    "crop": crop,
                    "season_sites": len(part),
                    "datasets": len(sets),
                    "method": method,
                    "mean_abs_error_days": round(float(np.mean(errors)), 1),
                    "fallback_share": round(fallback / len(part), 3),
                }
            )
    with (out / "held_out.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("held out by dataset: mean absolute error, days, weighted by season-sites")
    for method in methods:
        mine = [r for r in rows if r["method"] == method]
        weights = np.array([float(str(r["season_sites"])) for r in mine])
        err = np.array([float(str(r["mean_abs_error_days"])) for r in mine])
        fb = np.array([float(str(r["fallback_share"])) for r in mine])
        print(
            f"  {method}: {np.average(err, weights=weights):.1f} "
            f"(fell back for {np.average(fb, weights=weights):.0%})"
        )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
