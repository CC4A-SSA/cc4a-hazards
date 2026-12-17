"""Sum the 42 crop bands of MapSPAM 2020 physical area into one band of total crop area.

Usage::

    uv run python scripts/mapspam_total.py spam_phys-area_ha_all.tif phys_area_total_ha.tif

A cell is no data only where every band is. Needs the GDAL command-line tools. The bands
are read band-sequentially (ENVI, INTERLEAVE=BSQ); without that option GDAL may write the
bands interleaved by pixel, and a reshape to (band, row, column) scrambles the map while
keeping the total.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


def header_int(lines: list[str], key: str) -> int:
    """Return the integer after ``key =`` in an ENVI header."""
    return int(next(line for line in lines if line.startswith(key)).split("=")[1])


def main(argv: list[str]) -> int:
    src, dst = Path(argv[1]), Path(argv[2])
    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "bands.bin"
        subprocess.run(
            ["gdal_translate", "-q", "-of", "ENVI", "-co", "INTERLEAVE=BSQ", str(src), str(raw)],
            check=True,
        )
        header = raw.with_suffix(".hdr").read_text(encoding="utf-8")
        lines = header.splitlines()
        bands, rows, cols = (header_int(lines, k) for k in ("bands", "lines", "samples"))
        a = np.fromfile(raw, dtype=np.float32).reshape(bands, rows, cols)
        total = np.nansum(a, axis=0).astype(np.float32)
        total[np.all(np.isnan(a), axis=0)] = np.nan
        out = Path(t) / "total.bin"
        total.tofile(out)
        wanted = (
            "samples",
            "lines",
            "header offset",
            "file type",
            "data type",
            "interleave",
            "byte order",
            "map info",
            "coordinate system string",
            "data ignore value",
        )
        keep = ["ENVI", *[line for line in lines if line.startswith(wanted)]]
        out.with_suffix(".hdr").write_text("\n".join([*keep, "bands = 1"]) + "\n", encoding="utf-8")
        subprocess.run(
            [
                "gdal_translate",
                "-q",
                "-of",
                "GTiff",
                "-co",
                "COMPRESS=DEFLATE",
                "-a_nodata",
                "nan",
                str(out),
                str(dst),
            ],
            check=True,
        )
    print(f"{bands} bands, total {np.nansum(total) / 1e6:.1f} Mha -> {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
