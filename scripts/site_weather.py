"""Daily rainfall, maximum and minimum temperature at named sites, from the pinned sources.

Reads the run's pinned daily stores (CHIRPS v3 daily "rnl" rainfall and CHIRTS-ERA5
temperature) at the cell that holds each site, for whole years. The stores are not
sharded, so a point costs whole chunks: sites that share a chunk column are read
together, and each chunk is fetched once. Each block read is saved as it arrives, so an
interrupted run carries on where it stopped.

Values are the source's, not corrected: the temperature offset of decision 0010 is not
subtracted. A model run that needs corrected values subtracts the cell's offset from
both maximum and minimum (decision 0015).

Usage:
    CC4A_HAZARDS_DATA=... uv run python scripts/site_weather.py RUN.yaml SITES.csv OUT_DIR \
        [--first-year 1981] [--last-year 2025] [--dry-run]

SITES.csv has columns site, lat, lon.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import logging
from pathlib import Path

import numpy as np

from cc4a_hazards import sources
from cc4a_hazards.config import load_run

ROLES = ("rainfall", "tmax", "tmin")
COLUMNS = {"rainfall": "rain_mm", "tmax": "tmax_c", "tmin": "tmin_c"}
log = logging.getLogger("site_weather")


def read_sites(path: Path) -> list[tuple[str, float, float]]:
    with path.open(encoding="utf-8") as handle:
        return [(r["site"], float(r["lat"]), float(r["lon"])) for r in csv.DictReader(handle)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("sites", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--first-year", type=int, default=1981)
    parser.add_argument("--last-year", type=int, default=2025)
    parser.add_argument("--dry-run", action="store_true", help="count chunks, read nothing")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    cfg = load_run(args.run)
    sites = read_sites(args.sites)
    parts = args.out / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    throttle = sources.Throttle()
    series: dict[str, dict[str, np.ndarray]] = {}
    cells: dict[str, dict[str, list[float]]] = {name: {} for name, _, _ in sites}
    pins: dict[str, dict[str, str]] = {}
    dates: np.ndarray | None = None
    total_chunks = 0

    for role in ROLES:
        source = getattr(cfg.sources, role)
        cube = sources.open_daily(source)
        days = sources.day_slice(cube, args.first_year, args.last_year)
        ct, cr, cc = cube.array.chunks
        role_dates = cube.dates[days]
        if dates is None:
            dates = role_dates
        elif not np.array_equal(dates, role_dates):
            raise SystemExit(f"{role}: dates differ from the first source")
        # The cell holding each site, and the chunk column it falls in.
        groups: dict[tuple[int, int], list[tuple[str, int, int]]] = {}
        for name, lat, lon in sites:
            row = int(np.abs(cube.lats - lat).argmin())
            col = int(np.abs(cube.lons - lon).argmin())
            cells[name][role] = [round(float(cube.lats[row]), 4), round(float(cube.lons[col]), 4)]
            groups.setdefault((row // cr, col // cc), []).append((name, row, col))
        out = {name: np.full(days.stop - days.start, np.nan) for name, _, _ in sites}
        steps = range(days.start // ct, (days.stop - 1) // ct + 1)
        total_chunks += len(steps) * len(groups)
        log.info("%s: %d chunk columns x %d time chunks", role, len(groups), len(steps))
        if args.dry_run:
            continue
        for (tr, tc), members in groups.items():
            rows = [m[1] for m in members]
            cols = [m[2] for m in members]
            r0, c0 = min(rows), min(cols)
            row_span = slice(r0, max(rows) + 1)
            col_span = slice(c0, max(cols) + 1)
            for step in steps:
                t0 = max(step * ct, days.start)
                t1 = min((step + 1) * ct, days.stop)
                part = parts / f"{role}_{tr}_{tc}_{step}.npy"
                if part.exists():
                    picked = np.load(part)
                else:
                    block = sources.read_block(cube, slice(t0, t1), row_span, col_span, throttle)
                    picked = np.stack([block[:, r - r0, c - c0] for _, r, c in members], axis=1)
                    np.save(part.with_suffix(".tmp.npy"), picked)
                    part.with_suffix(".tmp.npy").rename(part)
                    log.info("%s tile %d,%d time chunk %d of %d", role, tr, tc, step, steps[-1])
                values = picked.astype(np.float64)
                values[picked == cube.fill] = np.nan
                for i, (name, _, _) in enumerate(members):
                    out[name][t0 - days.start : t1 - days.start] = values[:, i] * sources.SCALE
        series[role] = out
        pins[role] = {"url": source.url, "revision": source.revision, "variable": source.variable}

    log.info("chunks to read in all: %d", total_chunks)
    if args.dry_run or dates is None:
        return
    table = args.out / f"site_weather_{args.first_year}_{args.last_year}.csv"
    with table.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["site", "date", *COLUMNS.values()])
        for name, _, _ in sites:
            for i, day in enumerate(dates):
                writer.writerow(
                    [name, str(day)]
                    + ["" if np.isnan(v := series[role][name][i]) else f"{v:.1f}" for role in ROLES]
                )
    record = {
        "made_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "years": [args.first_year, args.last_year],
        "sites": [{"site": n, "lat": la, "lon": lo, "cells": cells[n]} for n, la, lo in sites],
        "sources": pins,
        "corrected": False,
        "note": "Source values. Temperature offset (decision 0010) not subtracted.",
        "missing_days": {
            name: {COLUMNS[r]: int(np.isnan(series[r][name]).sum()) for r in ROLES}
            for name, _, _ in sites
        },
        "table_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
    }
    (args.out / "site_weather.json").write_text(json.dumps(record, indent=2) + "\n")
    log.info("wrote %s", table)


if __name__ == "__main__":
    main()
