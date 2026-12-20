"""RiceAtlas units of Africa on the 0.05 degree lattice, with each unit's rice calendar.

Usage::

    uv run python scripts/riceatlas_units.py RiceCalendar_v1.shp riceatlas_africa.npz

The input is the RiceAtlas shapefile (Laborte et al. 2017; Harvard Dataverse
doi:10.7910/DVN/JE6R2R, CC0), downloaded by hand. The output holds ``unit`` (uint16,
rows north to south on the 0.05 degree lattice from 26 W to 64 E and 36 S to 38 N; 0
where no African unit holds the cell's centre, else the unit's ``OBJECTID``), the
grid's ``west``, ``north`` and ``step``, and one row per African unit: ``objectid``,
``iso``, ``num_crop``, ``method``, and per season (columns 1 to 3) ``name``,
``plant_pk``, ``harv_pk``, ``maturity`` and ``seed_age`` (0 where the unit has no such
season). A cell takes the unit that holds its centre (GDAL's default rule). Needs the
GDAL command-line tools. Reads the shapefile only; writes only the output.
"""

from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

WEST, SOUTH, EAST, NORTH, STEP = -26.0, -36.0, 64.0, 38.0, 0.05
WHERE = "CONTINENT = 'Africa'"
SEASONS = ("1", "2", "3")


def rasterise(shp: Path, tmp: Path) -> np.ndarray:
    """Return the OBJECTID of the African unit holding each cell's centre (0: none)."""
    out = tmp / "unit.envi"
    subprocess.run(
        [
            "gdal_rasterize", "-q", "-of", "ENVI", "-ot", "UInt16", "-init", "0",
            "-a", "OBJECTID", "-where", WHERE,
            "-te", str(WEST), str(SOUTH), str(EAST), str(NORTH),
            "-tr", str(STEP), str(STEP), str(shp), str(out),
        ],
        check=True,
    )  # fmt: skip
    rows, cols = round((NORTH - SOUTH) / STEP), round((EAST - WEST) / STEP)
    return np.fromfile(out, dtype="<u2").reshape(rows, cols)


def attributes(shp: Path, tmp: Path) -> list[dict[str, str]]:
    """Return the attribute rows of the African units."""
    out = tmp / "units.csv"
    subprocess.run(["ogr2ogr", "-q", "-f", "CSV", "-where", WHERE, str(out), str(shp)], check=True)
    with out.open(newline="", encoding="utf-8", errors="replace") as handle:
        return list(csv.DictReader(handle))


def number(text: str) -> float:
    """Return a field as a number; blank is 0, as RiceAtlas writes an absent season."""
    return float(text) if text.strip() else 0.0


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        sys.exit(__doc__)
    shp, target = Path(argv[1]), Path(argv[2])
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        unit = rasterise(shp, tmp)
        rows = attributes(shp, tmp)
    per_season = {
        key: np.array([[number(r[f"{key.upper()}{s}"]) for s in SEASONS] for r in rows])
        for key in ("plant_pk", "harv_pk", "maturity", "seed_age")
    }
    np.savez_compressed(
        target,
        unit=unit,
        west=WEST,
        north=NORTH,
        step=STEP,
        objectid=np.array([int(r["OBJECTID"]) for r in rows], dtype=np.int32),
        iso=np.array([r["ISO"] for r in rows]),
        num_crop=np.array([int(number(r["NUM_CROP"])) for r in rows], dtype=np.int8),
        method=np.array([r["METHOD"] for r in rows]),
        name=np.array([[r[f"NAME{s}"] for s in SEASONS] for r in rows]),
        **per_season,
    )
    held = np.unique(unit[unit > 0]).size
    print(f"{target}: {len(rows)} African units, {held} hold at least one cell centre")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
