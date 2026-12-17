"""Check the facts quoted in the Hub record against the release files (review rule 12).

Usage::

    uv run python scripts/check_release.py RELEASE_DIR CROP_AREA.tif

Reads the COGs through GDAL only (not the Zarr stores they were made from) and prints: the
extent of cells with data, cell count, zones present per class layer, crop-area shares of the
largest zones and of the warmest Atlas degree-day class and lowest seasonality class, and the
values of every layer at the worked-example cell (0.275 S, 36.075 E).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

EXAMPLE = (36.075, -0.275)


def read(path: Path, grid: Path | None = None) -> tuple[np.ndarray, dict]:
    info = json.loads(
        subprocess.run(
            ["gdalinfo", "-json", str(grid or path)], capture_output=True, text=True, check=True
        ).stdout
    )
    gt, (cols, rows) = info["geoTransform"], info["size"]
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "a.bin"
        args = ["gdalwarp", "-q", "-of", "ENVI", "-ot", "Float32", "-dstnodata", "nan"]
        if grid:  # crop area: sum onto the release grid
            args += [
                "-r",
                "sum",
                "-te",
                str(gt[0]),
                str(gt[3] + gt[5] * rows),
                str(gt[0] + gt[1] * cols),
                str(gt[3]),
                "-ts",
                str(cols),
                str(rows),
            ]
        subprocess.run([*args, str(path), str(raw)], check=True)
        a = np.fromfile(raw, dtype=np.float32).reshape(rows, cols)
    return a, {"gt": gt, "rows": rows, "cols": cols}


def main(argv: list[str]) -> int:
    rel, crop_tif = Path(argv[1]), Path(argv[2])
    zones, g = read(rel / "cc4a-zones.tif")
    ok = np.isfinite(zones) & (zones > 0)
    crop, _ = read(crop_tif, grid=rel / "cc4a-zones.tif")
    w = np.where(ok & np.isfinite(crop) & (crop > 0), crop, 0.0)
    gt = g["gt"]
    rr, cc = np.nonzero(ok)
    print(f"cells with data: {ok.sum()}; crop area on them: {w.sum() / 1e6:.1f} Mha")
    print(
        f"extent of cells: W {gt[0] + gt[1] * cc.min():.3f} E {gt[0] + gt[1] * (cc.max() + 1):.3f} "
        f"S {gt[3] + gt[5] * (rr.max() + 1):.3f} N {gt[3] + gt[5] * rr.min():.3f}"
    )
    for name in ("cc4a-zones", "gyga-zones", "warmth-bands", "fao-aez8", "rainy-seasons"):
        a, _ = read(rel / f"{name}.tif")
        codes, inv = np.unique(a[ok], return_inverse=True)
        area = np.bincount(inv, weights=w[ok])
        top = np.argsort(-area)[:3]
        print(
            f"{name}: {codes.size} present; largest by crop area "
            + ", ".join(f"{int(codes[i])} {area[i] / w.sum():.1%}" for i in top)
        )
        if name == "gyga-zones":
            print(
                f"  degree-day class 10: {w[ok & (a // 1000 == 10)].sum() / w.sum():.1%} "
                "of crop area; "
                f"seasonality class 1: {w[ok & (a % 10 == 1)].sum() / w.sum():.1%}"
            )
    r = int((gt[3] - EXAMPLE[1]) / -gt[5])
    c = int((EXAMPLE[0] - gt[0]) / gt[1])
    print(f"worked example cell row {r} col {c}:")
    for f in sorted(rel.glob("*.tif")):
        a, _ = read(f)
        print(f"  {f.stem}: {a[r, c]:.4g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
