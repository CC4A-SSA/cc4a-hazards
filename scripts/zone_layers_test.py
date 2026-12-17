"""Test published zone layers on the trial medians of cycle length (decision 0028, option b and c).

Usage::

    uv run python scripts/zone_layers_test.py SITES.csv OUT GAEZ_AEZ33.tif ARIDITY.tif KOPPEN.tif

``SITES.csv`` is the pooled table of season-sites (columns ``crop, lat, lon, days, country,
dataset_id``). The three rasters are read at each season-site with ``gdallocationinfo``
(GDAL must be on the path):

- GAEZ v5 AEZ, 33 classes, about 10 km (FAO, 2025);
- the Global Aridity Index v3.1, annual, stored times 10,000 (Zomer et al.);
- Köppen-Geiger 1991 to 2020 at 1 km (Beck et al. 2023, corrected 2026).

Schemes: ``country`` (baseline), ``gaez33``; ``gaez climate``, the same with the six
classes that are not climate (steep terrain, poor soils, irrigated, hydromorphic,
built-up, water) pooled as one; ``aridity`` in the UNEP classes; ``koppen``; and the
combinations ``gaez thermal x aridity`` (the thermal part of the GAEZ class),
``gaez33 x aridity`` and ``koppen x aridity``. The held-out test and the zone rule are
those of ``zone_schemes.py``: each dataset's season-sites estimated from the other
datasets, from the same zone where it holds at least 10 season-sites from at least 3
datasets, else from the crop as a whole. Writes ``site_layers.csv``, ``held_out.csv``
and ``zone_pass.csv`` (crop-zone pairs that pass the rule on all the data).
"""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

from zone_schemes import MIN_SITES, MIN_ZONE_DATASETS, held_out

NOT_CLIMATE = {25, 26, 27, 28, 32, 33}
GAEZ = {
    1: "Tropics lowland; semi-arid", 2: "Tropics lowland; sub-humid", 3: "Tropics lowland; humid",
    4: "Tropics highland; semi-arid", 5: "Tropics highland; sub-humid",
    6: "Tropics highland; humid", 7: "Sub-tropics warm; semi-arid",
    8: "Sub-tropics warm; sub-humid", 9: "Sub-tropics warm; humid",
    10: "Sub-tropics moderately cool; semi-arid", 11: "Sub-tropics moderately cool; sub-humid",
    12: "Sub-tropics moderately cool; humid", 13: "Sub-tropics cool; semi-arid",
    14: "Sub-tropics cool; sub-humid", 15: "Sub-tropics cool; humid",
    16: "Temperate moderate; dry", 17: "Temperate moderate; moist", 18: "Temperate moderate; wet",
    19: "Temperate cool; dry", 20: "Temperate cool; moist", 21: "Temperate cool; wet",
    22: "Cold no permafrost; dry", 23: "Cold no permafrost; moist", 24: "Cold no permafrost; wet",
    25: "Dominantly very steep terrain", 26: "Land with severe soil/terrain limitations",
    27: "Land with ample irrigated soils", 28: "Dominantly hydromorphic soils",
    29: "Desert/Arid climate", 30: "Boreal/Cold climate", 31: "Arctic/Very cold climate",
    32: "Dominantly built-up land", 33: "Dominantly water",
}  # fmt: skip
KOPPEN = [
    "Af", "Am", "Aw", "BWh", "BWk", "BSh", "BSk", "Csa", "Csb", "Csc", "Cwa", "Cwb", "Cwc",
    "Cfa", "Cfb", "Cfc", "Dsa", "Dsb", "Dsc", "Dsd", "Dwa", "Dwb", "Dwc", "Dwd", "Dfa", "Dfb",
    "Dfc", "Dfd", "ET", "EF",
]  # fmt: skip
SCHEMES = [
    "country",
    "gaez33",
    "gaez climate",
    "aridity",
    "koppen",
    "gaez thermal x aridity",
    "gaez33 x aridity",
    "koppen x aridity",
]


def sample(raster: Path, points: list[tuple[float, float]]) -> list[float | None]:
    """Read a raster at each (lon, lat); ``None`` where it has no value."""
    text = "\n".join(f"{lon} {lat}" for lon, lat in points) + "\n"
    run = subprocess.run(
        ["gdallocationinfo", "-valonly", "-wgs84", str(raster)],
        input=text,
        capture_output=True,
        text=True,
        check=True,
    )
    values: list[float | None] = []
    for line in run.stdout.splitlines():
        values.append(float(line) if line.strip() else None)
    if len(values) != len(points):
        raise SystemExit(f"{raster}: {len(values)} values for {len(points)} points")
    return values


def aridity_class(ai: float) -> str:
    """UNEP classes, as in the Global Aridity Index documentation."""
    if ai < 0.03:
        return "hyper-arid"
    if ai < 0.2:
        return "arid"
    if ai < 0.5:
        return "semi-arid"
    if ai < 0.65:
        return "dry sub-humid"
    return "humid"


def main(argv: list[str]) -> int:
    sites_path, out = Path(argv[1]), Path(argv[2])
    gaez, aridity, koppen = (Path(p) for p in argv[3:6])
    out.mkdir(parents=True, exist_ok=True)
    with sites_path.open(encoding="utf-8") as handle:
        sites = list(csv.DictReader(handle))
    points = [(float(s["lon"]), float(s["lat"])) for s in sites]
    g, a, k = sample(gaez, points), sample(aridity, points), sample(koppen, points)
    kept: list[dict[str, object]] = []
    missing = 0
    for s, gv, av, kv in zip(sites, g, a, k, strict=True):
        if gv is None or av is None or kv is None or gv in (0, 255) or kv == 0 or av < 0:
            missing += 1
            continue
        code = int(gv)
        label = GAEZ[code]
        arid = aridity_class(av / 10000)
        kg = KOPPEN[int(kv) - 1]
        thermal = label.split(";")[0] if code <= 24 else label
        kept.append(
            {
                **s,
                "gaez_code": code,
                "aridity_index": round(av / 10000, 4),
                "koppen_code": int(kv),
                "gaez33": label,
                "gaez climate": label if code not in NOT_CLIMATE else "not a climate class",
                "aridity": arid,
                "koppen": kg,
                "gaez thermal x aridity": f"{thermal}, {arid}",
                "gaez33 x aridity": f"{label}, {arid}",
                "koppen x aridity": f"{kg}, {arid}",
            }
        )
    with (out / "site_layers.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(kept[0]))
        writer.writeheader()
        writer.writerows(kept)
    print(
        f"season-sites: {len(sites)}; with a value in all three layers: {len(kept)}; "
        f"without: {missing}"
    )

    passing = []
    for scheme in SCHEMES:
        for crop in sorted({str(r["crop"]) for r in kept}):
            part = [r for r in kept if r["crop"] == crop]
            zones: dict[str, list[dict[str, object]]] = {}
            for r in part:
                zones.setdefault(str(r[scheme]), []).append(r)
            ok = [
                z
                for z, rows in zones.items()
                if len(rows) >= MIN_SITES
                and len({r["dataset_id"] for r in rows}) >= MIN_ZONE_DATASETS
            ]
            covered = sum(len(zones[z]) for z in ok)
            passing.append(
                {
                    "scheme": scheme,
                    "crop": crop,
                    "season_sites": len(part),
                    "zones": len(zones),
                    "zones_passing": len(ok),
                    "share_in_passing_zones": round(covered / len(part), 3),
                }
            )
    with (out / "zone_pass.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(passing[0]))
        writer.writeheader()
        writer.writerows(passing)
    for scheme in SCHEMES:
        rows = [p for p in passing if p["scheme"] == scheme]
        total = sum(int(str(p["season_sites"])) for p in rows)
        inside = sum(
            float(str(p["share_in_passing_zones"])) * int(str(p["season_sites"])) for p in rows
        )
        print(
            f"{scheme}: crop-zone pairs passing 10/3: "
            f"{sum(int(str(p['zones_passing'])) for p in rows)} of "
            f"{sum(int(str(p['zones'])) for p in rows)}; season-sites in them {inside / total:.0%}"
        )
    held_out(kept, SCHEMES, out, thermal=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
