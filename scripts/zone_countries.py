"""Make the country grid the ``zones`` stage keeps: Africa south of the Sahara (decision 0029).

Usage::

    uv run python scripts/zone_countries.py GAUL_VECTOR RUN.yaml OUT.npz

``GAUL_VECTOR`` is any GDAL-readable layer of FAO GAUL 2024 units with an ``iso3`` field,
for example the Adaptation Atlas's simplified second-level units (one layer). Units are
dissolved by ISO3; Algeria, Egypt, Libya, Morocco, Tunisia and Western Sahara are left
out; the rest are numbered 1, 2, ... in ISO3 order and rasterised on the run's grid (a cell
takes the country its centre falls in). Writes ``codes`` (int16, 0 outside), ``iso3``,
``west``, ``north`` and ``res``, and prints the file's SHA-256 for the run setting
``zone_countries``. Needs the GDAL command-line tools.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from cc4a_hazards.config import load_run

NORTH_AFRICA = ("DZA", "EGY", "LBY", "MAR", "TUN", "ESH")


def main(argv: list[str]) -> int:
    vector, run, out = Path(argv[1]), Path(argv[2]), Path(argv[3])
    grid = load_run(run).grid()
    info = json.loads(
        subprocess.run(
            ["ogrinfo", "-json", "-so", str(vector)], capture_output=True, text=True, check=True
        ).stdout
    )
    layer = info["layers"][0]["name"]
    left_out = ", ".join(f"'{c}'" for c in NORTH_AFRICA)
    with tempfile.TemporaryDirectory() as t:
        gpkg, raw = Path(t) / "countries.gpkg", Path(t) / "codes.bin"
        sql = (
            "SELECT iso3, dense_rank() OVER (ORDER BY iso3) AS cid, "
            f'ST_Union(ST_MakeValid(geometry)) AS geom FROM "{layer}" '
            f"WHERE iso3 NOT IN ({left_out}) GROUP BY iso3"
        )
        subprocess.run(
            [
                "ogr2ogr",
                "-f",
                "GPKG",
                str(gpkg),
                str(vector),
                "-dialect",
                "SQLite",
                "-nln",
                "countries",
                "-nlt",
                "MULTIPOLYGON",
                "-sql",
                sql,
            ],
            check=True,
        )
        listed = json.loads(
            subprocess.run(
                [
                    "ogrinfo",
                    "-json",
                    "-features",
                    "-dialect",
                    "SQLite",
                    "-sql",
                    "SELECT cid, iso3 FROM countries ORDER BY cid",
                    str(gpkg),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )
        iso3 = [f["properties"]["iso3"] for f in listed["layers"][0]["features"]]
        subprocess.run(
            [
                "gdal_rasterize",
                "-q",
                "-a",
                "cid",
                "-of",
                "ENVI",
                "-ot",
                "Int16",
                "-init",
                "0",
                "-te",
                str(grid.west),
                str(grid.south),
                str(grid.east),
                str(grid.north),
                "-ts",
                str(grid.ncols),
                str(grid.nrows),
                "-l",
                "countries",
                str(gpkg),
                str(raw),
            ],
            check=True,
        )
        codes = np.fromfile(raw, dtype=np.int16).reshape(grid.nrows, grid.ncols)
    np.savez_compressed(
        out, codes=codes, iso3=np.array(iso3), west=grid.west, north=grid.north, res=grid.res
    )
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{len(iso3)} countries, {int((codes > 0).sum())} cells -> {out}\nsha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
