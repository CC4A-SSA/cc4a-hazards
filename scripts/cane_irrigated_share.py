"""Irrigated share of sugarcane from MapSPAM 2020: irrigated over all physical area.

Usage::

    uv run python scripts/cane_irrigated_share.py \
        spam_phys-area_ha_irrigated.tif spam_phys-area_ha_all.tif cane_irrigated_share.npz

The inputs are the Adaptation Atlas's analysis-ready MapSPAM 2020 files (decision 0030,
licence register). The output holds ``share`` (float32, rows north to south, NaN where
MapSPAM has no cane), ``total_ha`` (all cane physical area), and the grid's ``west``,
``north`` and ``step`` in degrees. The ``perennials`` stage reads it through the run
setting ``cane_irrigation``. Needs the GDAL command-line tools.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

BAND = "sugc"


def header_value(lines: list[str], key: str) -> str:
    """Return the text after ``key =`` in an ENVI header."""
    return next(line for line in lines if line.startswith(key)).split("=", 1)[1].strip()


def band_number(path: Path, name: str) -> int:
    """Return the 1-based number of the band whose description is ``name``."""
    info = subprocess.run(["gdalinfo", str(path)], check=True, capture_output=True, text=True)
    number = 0
    for line in info.stdout.splitlines():
        if line.startswith("Band "):
            number = int(line.split()[1])
        elif line.strip() == f"Description = {name}":
            return number
    raise SystemExit(f"{path}: no band described as {name!r}")


def read_band(path: Path, name: str) -> tuple[np.ndarray, float, float, float]:
    """Read one band as float64, no data as NaN, with the grid's west, north and step."""
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "band.bin"
        subprocess.run(
            [
                "gdal_translate",
                "-q",
                "-b",
                str(band_number(path, name)),
                "-of",
                "ENVI",
                str(path),
                str(raw),
            ],
            check=True,
        )
        lines = raw.with_suffix(".hdr").read_text(encoding="utf-8").splitlines()
        rows, cols = int(header_value(lines, "lines")), int(header_value(lines, "samples"))
        if header_value(lines, "data type") != "4":
            raise SystemExit(f"{path}: expected float32")
        info = header_value(lines, "map info").strip("{}").split(",")
        west, north, step = float(info[3]), float(info[4]), float(info[5])
        if abs(float(info[6]) - step) > 1e-9 or float(info[1]) != 1 or float(info[2]) != 1:
            raise SystemExit(f"{path}: expected square cells referenced at their corner")
        a = np.fromfile(raw, dtype=np.float32).reshape(rows, cols).astype(np.float64)
    a[~np.isfinite(a) | (a < 0)] = np.nan
    return a, west, north, step


def main(argv: list[str]) -> int:
    irrigated, west, north, step = read_band(Path(argv[1]), BAND)
    total, west2, north2, step2 = read_band(Path(argv[2]), BAND)
    if (west, north, step) != (west2, north2, step2) or irrigated.shape != total.shape:
        raise SystemExit("the two files are not on the same grid")
    has = np.isfinite(total) & (total > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where(has, np.nan_to_num(irrigated) / np.where(has, total, 1), np.nan)
    share = np.clip(share, 0, 1).astype(np.float32)
    np.savez_compressed(
        argv[3],
        share=share,
        total_ha=np.where(has, total, 0).astype(np.float32),
        west=west,
        north=north,
        step=step,
    )
    print(
        f"cane: {np.nansum(irrigated):,.0f} of {np.nansum(total):,.0f} ha irrigated; "
        f"{int(has.sum())} cells with cane, {int((share >= 0.8).sum())} at a share of 0.8 or "
        f"more -> {argv[3]}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
