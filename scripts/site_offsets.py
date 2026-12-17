"""Correct the site weather of ``site_weather.py`` by the offsets of decisions 0010 and 0027.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/site_offsets.py RUN.yaml SITE_DIR [SITE ...]

``SITE_DIR`` holds ``site_weather_FIRST_LAST.csv`` and ``site_weather.json`` from
``site_weather.py``. The run file gives the two station tables (``tmax_correction``
and ``tmin_correction``, under ``inputs/`` in the data root). The script does what the
``tmax-offset`` and ``tmin-offset`` stages do for a box, for the temperature cell of
each site instead:

1. fits the two models on their station tables, as the stages do;
2. works out the thirteen values describing each site's cell: from the site's own
   daily series over the tables' years, and from the ETOPO 2022 relief model (read over
   the network, a small box per site, and the coarse read of Africa for the distance
   to the sea; tiles are kept under ``cache/relief/``);
3. estimates each cell's two offsets with their standard errors, and writes
   ``site_weather_corrected_FIRST_LAST.csv`` (maximum and minimum less their offsets,
   rounded to tenths as ``dekads`` does) and ``site_offsets.json``.

Rainfall is copied unchanged. Only the sites named are corrected, else all of them.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from cc4a_hazards import relief
from cc4a_hazards.config import load_run
from cc4a_hazards.tmax_offset import (
    ROUGH_DEG,
    TMIN_MIN_RANGE_KM,
    CellValues,
    Coast,
    OffsetModel,
    feature_matrix,
    read_stations,
    relief_values,
    station_matrix,
)

RES = 0.05


def main(argv: list[str]) -> int:
    cfg = load_run(Path(argv[1]))
    folder = Path(argv[2])
    record = json.loads((folder / "site_weather.json").read_text(encoding="utf-8"))
    first, last = record["years"]
    wanted = set(argv[3:]) or {s["site"] for s in record["sites"]}
    sites = [s for s in record["sites"] if s["site"] in wanted]
    fixes = {"tmax": cfg.tmax_correction, "tmin": cfg.tmin_correction}
    if None in fixes.values():
        raise SystemExit("the run file must set both tmax_correction and tmin_correction")
    years = {(f.first_year, f.last_year) for f in fixes.values() if f is not None}
    if len(years) != 1:
        raise SystemExit("the two station tables must cover the same years")
    ((y0, y1),) = years

    series: dict[str, dict[str, list[float]]] = {s["site"]: {} for s in sites}
    dates: dict[str, list[str]] = {s["site"]: [] for s in sites}
    table = folder / f"site_weather_{first}_{last}.csv"
    with table.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["site"] not in series:
                continue
            dates[row["site"]].append(row["date"])
            for column in ("rain_mm", "tmax_c", "tmin_c"):
                value = float(row[column]) if row[column] else float("nan")
                series[row["site"]].setdefault(column, []).append(value)

    cells: dict[str, list[float]] = {}
    lats, lons = [], []
    for site in sites:
        name = site["site"]
        day = np.array(dates[name], dtype="datetime64[D]")
        year = day.astype("datetime64[Y]").astype(int) + 1970
        pick = (year >= y0) & (year <= y1)
        sums = CellValues((1,))
        sums.add(
            np.array(series[name]["tmax_c"])[pick][:, None],
            np.array(series[name]["tmin_c"])[pick][:, None],
            np.array(series[name]["rain_mm"])[pick][:, None],
            day[pick].astype("datetime64[M]").astype(int) % 12,
        )
        for key, value in sums.values().items():
            cells.setdefault(key, []).append(float(value[0]))
        lat, lon = site["cells"]["tmax"]
        lats.append(lat)
        lons.append(lon)
        heights, zlats, zlons = relief.fetch(
            lat - RES / 2 - ROUGH_DEG - relief.STEP,
            lat + RES / 2 + ROUGH_DEG + relief.STEP,
            lon - RES / 2 - ROUGH_DEG - relief.STEP,
            lon + RES / 2 + ROUGH_DEG + relief.STEP,
            1,
        )
        for key, value in relief_values(
            heights, zlats, zlons, np.array([lat]), np.array([lon]), RES
        ).items():
            cells.setdefault(key, []).append(float(value[0]))
    values = {key: np.array(v) for key, v in cells.items()}
    values["lat"], values["lon"] = np.array(lats), np.array(lons)
    values["coast_km"] = Coast().distance_km(values["lat"], values["lon"])
    values["height_diff_m"] = np.zeros(len(sites))
    x = feature_matrix(values)

    offsets: dict[str, dict[str, np.ndarray]] = {}
    fitted: dict[str, object] = {}
    for what, fix in fixes.items():
        assert fix is not None
        stations = read_stations(fix)
        model = OffsetModel(TMIN_MIN_RANGE_KM if what == "tmin" else 10.0).fit(
            station_matrix(stations), np.array([float(r["bias"]) for r in stations])
        )
        offset, se, se_station = model.predict(x)
        offsets[what] = {"offset": offset, "se": se, "se_station": se_station}
        fitted[what] = {"stations": fix.stations, "sha256": fix.sha256, **model.summary()}

    out = folder / f"site_weather_corrected_{first}_{last}.csv"
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["site", "date", "rain_mm", "tmax_c", "tmin_c"])
        for i, site in enumerate(sites):
            name = site["site"]
            shift = {w: round(float(offsets[w]["offset"][i]), 1) for w in offsets}
            for j, day in enumerate(dates[name]):
                rain = series[name]["rain_mm"][j]
                tmax = series[name]["tmax_c"][j] - shift["tmax"]
                tmin = series[name]["tmin_c"][j] - shift["tmin"]
                writer.writerow(
                    [name, day] + ["" if np.isnan(v) else f"{v:.1f}" for v in (rain, tmax, tmin)]
                )
    result = {
        "made_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "from": {"table": table.name, "sha256": record.get("table_sha256")},
        "years_for_cell_values": [y0, y1],
        "models": fitted,
        "sites": [
            {
                "site": site["site"],
                "cell": [values["lat"][i], values["lon"][i]],
                "coast_km": round(float(values["coast_km"][i]), 1),
                "cell_height_m": round(float(values["cell_height_m"][i]), 1),
                **{
                    f"{w}_{k}_c": round(float(offsets[w][k][i]), 2)
                    for w in offsets
                    for k in ("offset", "se", "se_station")
                },
            }
            for i, site in enumerate(sites)
        ],
        "note": "Corrected = source less offset, offsets rounded to tenths (decisions 0010, 0027).",
        "table_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    (folder / "site_offsets.json").write_text(json.dumps(result, indent=2) + "\n")
    for row in result["sites"]:
        print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
