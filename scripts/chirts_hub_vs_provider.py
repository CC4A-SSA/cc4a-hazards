"""Compare the pipeline's daily temperature copies with the provider's own daily files.

Usage::

    uv run python scripts/chirts_hub_vs_provider.py TIF_DIR DAILY.zarr TMIN.zarr [...]

The pipeline reads CHIRTS-ERA5 from a copy on the Hugging Face Hub, not from its
provider (decision 0009). This check takes a few of the provider's daily global
GeoTIFFs (``CHIRTS-ERA5.daily_Tmax.YYYY.MM.DD.tif`` and ``..._Tmin...``) and compares
them, cell by cell, with the same days in the run's daily copies (``daily.zarr`` from
``acquire``, ``tmin.zarr`` from ``acquire-tmin``). Pass the stores of one or more runs
as pairs.

The GeoTIFFs are cut to each run's box with ``gdal_translate`` (GDAL must be on the
path) and read as raw 32-bit floats. The copy holds tenths of a degree, so a cell
agrees when the two differ by 0.05 degC or less. It reports, per run, variable and day:
the cells compared, the share that agree, the largest difference, and cells with data
in only one of the two. It also checks that the grids line up.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import xarray as xr

NAME = re.compile(r"CHIRTS-ERA5\.daily_(Tmax|Tmin)\.(\d{4})\.(\d{2})\.(\d{2})\.tif$")
TOLERANCE = 0.05


def cut(
    tif: Path, west: float, north: float, east: float, south: float, out: Path
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cut a GeoTIFF to a box: values (rows north to south), cell-centre lats and lons."""
    raw = out / (tif.stem + ".img")
    subprocess.run(
        ["gdal_translate", "-q", "-of", "ENVI", "-ot", "Float32",
         "-projwin", str(west), str(north), str(east), str(south), str(tif), str(raw)],
        check=True,
    )  # fmt: skip
    info = json.loads(
        subprocess.run(["gdalinfo", "-json", str(raw)], check=True, capture_output=True).stdout
    )
    cols, rows = info["size"]
    gt = info["geoTransform"]
    values = np.fromfile(raw, dtype="<f4").reshape(rows, cols).astype(np.float64)
    band = info["bands"][0]
    nodata = band.get("noDataValue")
    if nodata is not None:
        values[values == nodata] = np.nan
    values[values < -900] = np.nan
    lats = gt[3] + gt[5] * (np.arange(rows) + 0.5)
    lons = gt[0] + gt[1] * (np.arange(cols) + 0.5)
    return values, lats, lons


def main(argv: list[str]) -> int:
    tif_dir = Path(argv[1])
    stores = [Path(p) for p in argv[2:]]
    pairs = list(zip(stores[0::2], stores[1::2], strict=True))
    tifs = sorted(p for p in tif_dir.glob("*.tif") if NAME.search(p.name))
    print(
        "run, variable, day: cells compared, share within 0.05 degC, largest difference, "
        "data in provider only, in copy only"
    )
    worst = 0.0
    with tempfile.TemporaryDirectory() as scratch:
        for daily_path, tmin_path in pairs:
            daily = xr.open_zarr(daily_path, mask_and_scale=True)
            tmin = xr.open_zarr(tmin_path, mask_and_scale=True)
            lats, lons = daily.lat.values, daily.lon.values
            res = float(lons[1] - lons[0])
            west, east = lons[0] - res / 2, lons[-1] + res / 2
            north, south = lats[0] + res / 2, lats[-1] - res / 2
            for tif in tifs:
                match = NAME.search(tif.name)
                assert match is not None
                var, y, m, d = match.groups()
                day = np.datetime64(f"{y}-{m}-{d}")
                copy = (daily.tmax if var == "Tmax" else tmin.tmin).sel(time=day).values
                provider, plats, plons = cut(tif, west, north, east, south, Path(scratch))
                if provider.shape != copy.shape or not (
                    np.allclose(plats, lats, atol=1e-4) and np.allclose(plons, lons, atol=1e-4)
                ):
                    print(
                        f"{daily_path.parts[-4]}, {var}, {day}: grids differ, provider "
                        f"{provider.shape} from {plats[0]:.4f}, {plons[0]:.4f}; copy "
                        f"{copy.shape} from {lats[0]:.4f}, {lons[0]:.4f}"
                    )
                    continue
                both = np.isfinite(provider) & np.isfinite(copy)
                diff = np.abs(provider[both] - copy[both])
                largest = float(diff.max()) if diff.size else float("nan")
                worst = max(worst, largest if diff.size else 0.0)
                print(
                    f"{daily_path.parts[-4]}, {var}, {day}: {both.sum()}, "
                    f"{(diff <= TOLERANCE).mean():.4%}, {largest:.2f}, "
                    f"{int((np.isfinite(provider) & ~np.isfinite(copy)).sum())}, "
                    f"{int((~np.isfinite(provider) & np.isfinite(copy)).sum())}"
                )
    print(f"largest difference anywhere: {worst:.2f} degC")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
