"""Daily weather and season onsets at named points, corrected as the pipeline corrects them.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/export_site_points.py SITES.csv OUT_DIR [SITE ...]

``SITES.csv`` has columns ``site, run, lat, lon``, where ``run`` names a run file under
``runs/`` whose box holds the point. Reads the current outputs of that run's stages (the
keys the run settings give now, not the newest folder on disk): the daily copies
(``acquire``, ``acquire-tmin``), both offsets (``tmax-offset``, decision 0010;
``tmin-offset``, decision 0027) and ``onset``. Writes per site
``pipeline_<site>_1984_2024.csv``: ``date, rain, tmax_raw, tmin_raw, tmax, tmin``, where
``tmax`` and ``tmin`` are the source less each one's own offset; and ``export_meta.json``
with the cell, both offsets and their standard errors, the rainfall regime and the
usual and yearly onsets. The column layout follows the crop-model work's earlier export,
which shifted the minimum by the maximum's offset (decision 0015).
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from cc4a_hazards.config import load_run
from cc4a_hazards.runner import output_dir
from cc4a_hazards.stages import get_stage

YEARS = ("1984", "2024")


def store(run: str, stage: str, name: str) -> xr.Dataset:
    cfg = load_run(Path("runs") / f"{run}.yaml")
    return xr.open_zarr(output_dir(cfg, get_stage(stage)) / name)


def main(argv: list[str]) -> int:
    sites_path, out = Path(argv[1]), Path(argv[2])
    only = set(argv[3:])
    out.mkdir(parents=True, exist_ok=True)
    meta_path = out / "export_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    with sites_path.open(encoding="utf-8") as handle:
        sites = [r for r in csv.DictReader(handle) if not only or r["site"] in only]
    for s in sites:
        run, name = s["run"], s["site"]
        pick = {"lat": float(s["lat"]), "lon": float(s["lon"]), "method": "nearest"}
        daily = store(run, "acquire", "daily.zarr").sel(**pick)
        nights = store(run, "acquire-tmin", "tmin.zarr").sel(**pick)
        high = store(run, "tmax-offset", "tmax_offset.zarr").sel(**pick)
        low_store = store(run, "tmin-offset", "tmin_offset.zarr")
        if not low_store.attrs.get("corrected"):
            raise SystemExit(f"{run}: tmin-offset holds no correction; set tmin_correction")
        low = low_store.sel(**pick)
        onset = store(run, "onset", "onset.zarr").sel(**pick)
        off_high, off_low = float(high.offset), float(low.offset)
        df = pd.DataFrame(
            {
                "rain": daily.rainfall.to_series(),
                "tmax_raw": daily.tmax.to_series(),
                "tmin_raw": nights.tmin.to_series(),
            }
        ).loc[YEARS[0] : YEARS[1]]
        df["tmax"], df["tmin"] = df.tmax_raw - off_high, df.tmin_raw - off_low
        if df.isna().any().any():
            raise SystemExit(f"{name}: gaps {df.isna().sum().to_dict()}")
        crossed = int((df.tmax < df.tmin).sum())
        df.round(2).to_csv(out / f"pipeline_{name}_{YEARS[0]}_{YEARS[1]}.csv", index_label="date")
        years = int(YEARS[1]) - int(YEARS[0]) + 1
        meta[name] = {
            "run": run,
            "cell_lat": round(float(daily.lat), 3),
            "cell_lon": round(float(daily.lon), 3),
            "tmax_offset": round(off_high, 3),
            "tmax_offset_se": round(float(high.se), 3),
            "tmin_offset": round(off_low, 3),
            "tmin_offset_se": round(float(low.se), 3),
            "days_tmin_above_tmax": crossed,
            "regime": int(onset.regime),
            "mean_start": {
                int(se): None
                if np.isnan(float(onset.mean_start.sel(season=se)))
                else round(float(onset.mean_start.sel(season=se)))
                for se in onset.season.values
            },
            "onset": {
                int(se): {
                    int(y): None if np.isnan(v) else int(v)
                    for y, v in zip(
                        onset.year.values, onset.onset.sel(season=se).values, strict=True
                    )
                }
                for se in onset.season.values
            },
            "tmax_mean": round(float(df.tmax.mean()), 2),
            "tmin_mean": round(float(df.tmin.mean()), 2),
            "rain_year": round(float(df.rain.sum() / years), 1),
        }
        shown = {k: v for k, v in meta[name].items() if k != "onset"}
        print(name, shown)
    meta_path.write_text(json.dumps(meta, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
