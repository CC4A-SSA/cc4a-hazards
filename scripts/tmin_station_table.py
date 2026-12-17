"""Make the station table that the ``tmin-offset`` stage is fitted on (decision 0027).

Usage::

    uv run python scripts/tmin_station_table.py CHECK.csv STATIONS.csv OUT.csv

``CHECK.csv`` is what ``tmin_at_climat_stations.py`` writes: for each station with
CLIMAT minima in every calendar month, the offset of the source's minimum
(``bias_tmin``, source less station, degC). ``STATIONS.csv`` is the maximum's station
table (``station_offsets_2015_2024.csv``), which holds the values describing each
station's cell. The output has the same columns as that table, with ``bias`` set to
the minimum's offset and one row per station of ``CHECK.csv``, in the order of the
station table, so the stage can fit on it unchanged. It reads no data over the network.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    check, stations, out = Path(argv[1]), Path(argv[2]), Path(argv[3])
    with check.open(encoding="utf-8") as handle:
        offsets = {r["station"]: r["bias_tmin"] for r in csv.DictReader(handle)}
    with stations.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        rows = [r for r in reader if r["station"] in offsets]
    for row in rows:
        row["bias"] = offsets[row["station"]]
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} stations written to {out}")
    return 0 if len(rows) == len(offsets) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
