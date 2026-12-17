"""Write the zones as Cloud Optimized GeoTIFFs with legend tables (decision 0029).

Usage::

    uv run python scripts/export_layers.py ZONES.zarr OUT_DIR

``ZONES.zarr`` is the output of the ``zones`` stage, run with ``zone_countries`` set to the
countries of Africa south of the Sahara (``scripts/zone_countries.py``); cells outside them are
no data in every layer. Writes to ``OUT_DIR``, locally:

- class layers, 16-bit integers, 0 = no data: ``cc4a-zones.tif`` (the lead layer),
  ``gyga-zones.tif``, ``warmth-bands.tif``, ``fao-aez8.tif``, ``rainy-seasons.tif``;
- value layers, 32-bit floats, NaN = no data: ``degree-days.tif``, ``rainfall.tif``,
  ``reference-et.tif``, ``aridity-index.tif``, ``temperature-seasonality.tif``,
  ``growing-period.tif``, ``elevation.tif``;
- ``legend-*.csv`` for every class layer, and ``files.csv`` (file, what it holds, unit,
  SHA-256).

Needs the GDAL command-line tools.
"""

from __future__ import annotations

import csv
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr

from cc4a_hazards.zone_layers import GYGA_AI, GYGA_GDD, GYGA_TS_C, LGP_DAYS
from cc4a_hazards.zones import WARMTH_BANDS_C, YEAR_DAYS

WARMTH = {1: "cool", 2: "moderately cool", 3: "warm", 4: "hot"}
WARMTH_RANGE = {1: "15 °C or less", 2: "15 to 20 °C", 3: "20 to 25 °C", 4: "above 25 °C"}
DRYNESS = {1: "arid", 2: "semi-arid", 3: "dry sub-humid", 4: "humid"}
DRYNESS_RANGE = {1: "below 0.2", 2: "0.2 to 0.5", 3: "0.5 to 0.65", 4: "0.65 or more"}
SEASONS = {1: "one rainy season", 2: "two rainy seasons"}
FAO8 = [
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
CLASS_FILES = {
    "cc4a-zones": ("cc4a32", "CC4A climate zone: warmth x 100 + dryness x 10 + rainy seasons"),
    "gyga-zones": ("gyga", "Global Yield Gap Atlas climate zone code, rebuilt"),
    "warmth-bands": ("thermal4", "Warmth band, 1 to 4"),
    "fao-aez8": ("aez_fao", "FAO agro-ecological zone, eight classes plus subtropics, 1 to 9"),
    "rainy-seasons": ("modality", "Rainy seasons a year, 1 or 2"),
}
VALUE_FILES = {
    "degree-days": ("gdd0", "Growing degree days above 0 °C a year", "°C d"),
    "rainfall": ("rain_mm", "Rainfall a year", "mm"),
    "reference-et": ("pet_mm", "Reference evapotranspiration a year, Hargreaves", "mm"),
    "aridity-index": ("aridity", "Rainfall over reference evapotranspiration", "1"),
    "temperature-seasonality": (
        "tseason_c",
        "Standard deviation of the 12 monthly mean temperatures",
        "°C",
    ),
    "growing-period": ("lgp_days", "Length of growing period a year", "days"),
    "elevation": ("height_m", "Mean height of the cell above sea level, ETOPO 2022", "m"),
}


def write_cog(a: np.ndarray, lat: np.ndarray, lon: np.ndarray, path: Path, nodata: str) -> None:
    res = float(round(lon[1] - lon[0], 6))
    envi_type = {"int16": 2, "float32": 4}[str(a.dtype)]
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "a.bin"
        a.tofile(raw)
        raw.with_suffix(".hdr").write_text(
            "ENVI\n"
            f"samples = {lon.size}\nlines = {lat.size}\nbands = 1\nheader offset = 0\n"
            f"file type = ENVI Standard\ndata type = {envi_type}\ninterleave = bsq\n"
            f"byte order = 0\nmap info = {{Geographic Lat/Lon, 1, 1, {lon[0] - res / 2}, "
            f"{lat[0] + res / 2}, {res}, {res}, WGS-84}}\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                "gdal_translate",
                "-q",
                "-of",
                "COG",
                "-a_srs",
                "EPSG:4326",
                "-a_nodata",
                nodata,
                "-co",
                "COMPRESS=DEFLATE",
                "-co",
                "PREDICTOR=YES",
                str(raw),
                str(path),
            ],
            check=True,
        )


def span(limits: list[float], k: int, top: int) -> str:
    """Range of class k (1-based) from its lower limits; upper limits inclusive."""
    if k == 1:
        return f"up to {limits[1]}"
    if k == top:
        return f"above {limits[k - 1]}"
    return f"above {limits[k - 1]} to {limits[k]}"


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def legends(out: Path) -> None:
    write_csv(
        out / "legend-cc4a-zones.csv",
        [
            {
                "code": t * 100 + m * 10 + s,
                "name": f"{WARMTH[t].capitalize()}, {DRYNESS[m]}, {SEASONS[s]}",
                "warmth": f"{WARMTH[t]} ({WARMTH_RANGE[t]} mean temperature)",
                "dryness": f"{DRYNESS[m]} (aridity index {DRYNESS_RANGE[m]})",
                "rainy_seasons": s,
            }
            for t in WARMTH
            for m in DRYNESS
            for s in SEASONS
        ],
    )
    gdd, ai, ts = [0.0, *GYGA_GDD], [0.0, *GYGA_AI], [0.0, *GYGA_TS_C]
    write_csv(
        out / "legend-gyga-zones.csv",
        [
            {
                "code": g * 1000 + (a - 1) * 100 + s,
                "degree_day_class": g,
                "degree_days": span(gdd, g, 10),
                "aridity_class": a,
                "aridity_index": span(ai, a, 10),
                "seasonality_class": s,
                "seasonality_c": span(ts, s, 3),
            }
            for g in range(1, 11)
            for a in range(1, 11)
            for s in range(1, 4)
        ],
    )
    dd = [round(b * YEAR_DAYS) for b in WARMTH_BANDS_C]
    write_csv(
        out / "legend-warmth-bands.csv",
        [
            {
                "code": 1,
                "name": WARMTH[1],
                "mean_temperature": WARMTH_RANGE[1],
                "degree_days_above_0C": f"up to {dd[0]}",
            },
            {
                "code": 2,
                "name": WARMTH[2],
                "mean_temperature": WARMTH_RANGE[2],
                "degree_days_above_0C": f"above {dd[0]} to {dd[1]}",
            },
            {
                "code": 3,
                "name": WARMTH[3],
                "mean_temperature": WARMTH_RANGE[3],
                "degree_days_above_0C": f"above {dd[1]} to {dd[2]}",
            },
            {
                "code": 4,
                "name": WARMTH[4],
                "mean_temperature": WARMTH_RANGE[4],
                "degree_days_above_0C": f"above {dd[2]}",
            },
        ],
    )
    lgp = {
        "humid": f"more than {LGP_DAYS[2]:g}",
        "sub-humid": f"{LGP_DAYS[1]:g} to {LGP_DAYS[2]:g}",
        "semi-arid": f"{LGP_DAYS[0]:g} to {LGP_DAYS[1]:g}",
        "arid": f"less than {LGP_DAYS[0]:g}",
    }
    write_csv(
        out / "legend-fao-aez8.csv",
        [
            {
                "code": i + 1,
                "name": n,
                "growing_period_days": "" if n == "subtropical" else lgp[n.split(" ", 1)[1]],
                "rule": "a month below 18 °C at sea level"
                if n == "subtropical"
                else (
                    "growing-period mean above 20 °C"
                    if n.startswith("warm")
                    else "growing-period mean 20 °C or less"
                ),
            }
            for i, n in enumerate(FAO8)
        ],
    )
    write_csv(
        out / "legend-rainy-seasons.csv",
        [
            {"code": 1, "name": "one rainy season (or dry)"},
            {"code": 2, "name": "two rainy seasons"},
        ],
    )


def main(argv: list[str]) -> int:
    z = xr.open_zarr(argv[1], mask_and_scale=False).load()
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    lat, lon = z.lat.values, z.lon.values
    ok = (z.country.values > 0) & (z.cc4a32.values > 0)
    index: list[dict[str, object]] = []
    for name, (key, what) in CLASS_FILES.items():
        write_cog(
            np.where(ok, z[key].values, 0).astype(np.int16), lat, lon, out / f"{name}.tif", "0"
        )
        index.append(
            {
                "file": f"{name}.tif",
                "holds": what,
                "unit": "class code",
                "legend": f"legend-{name}.csv",
            }
        )
    for name, (key, what, unit) in VALUE_FILES.items():
        a = np.where(ok, z[key].values, np.nan).astype(np.float32)
        write_cog(a, lat, lon, out / f"{name}.tif", "nan")
        index.append({"file": f"{name}.tif", "holds": what, "unit": unit, "legend": ""})
    legends(out)
    for row in index:
        row["sha256"] = hashlib.sha256((out / str(row["file"])).read_bytes()).hexdigest()
    write_csv(out / "files.csv", index)
    print(f"wrote {len(index)} layers to {out}; {int(ok.sum())} cells")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
