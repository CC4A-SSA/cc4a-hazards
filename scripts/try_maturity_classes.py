r"""Try maturity classes and an allowance after the rains, without changing the calendar.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/try_maturity_classes.py RUN_FILE CROP \
        TOTALS DAYS[,DAYS...] [NAME:LAT:LON ...]

Decision 0018. Builds the season calendar in a temporary folder with the crop's
maturity classes set to ``TOTALS`` (thermal times from the shortest to the longest,
separated by ``;``), once for each number of days allowed between the usual end of
the rains and maturity. For each it prints, per season, the share of cells in each
class, the share in which no class fits, and the median cycle; and at the places
named, the class and the cycle. The calendar of the run is not touched.
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import xarray as xr

from cc4a_hazards import season_calendar
from cc4a_hazards.config import load_run
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage


def main(
    run_file: Path, crop: str, totals: tuple[float, ...], allowed: list[int], places: list[str]
) -> None:
    cfg = load_run(run_file)
    inputs = {name: output_dir(cfg, get_stage(name)) for name in ("onset", "dekads")}
    for name, directory in inputs.items():
        if not is_complete(directory):
            raise SystemExit(f"run the {name} stage first: {directory} is not complete")
    names = tuple(f"{total:.0f}" for total in totals)
    shipped = season_calendar.load_methods()
    if crop not in {m.crop for m in shipped}:
        raise SystemExit(f"unknown crop '{crop}'")
    trial = tuple(
        replace(m, classes=names, thermal_times=totals) if m.crop == crop else m for m in shipped
    )
    season_calendar.load_methods = lambda: trial  # type: ignore[assignment]
    print(f"run {cfg.name}, {crop}, classes of {', '.join(names)} degree days")
    for days in allowed:
        season_calendar.FIT_PAST_END = days
        with tempfile.TemporaryDirectory() as scratch:
            season_calendar.build(cfg, inputs, Path(scratch))
            cal = xr.open_zarr(Path(scratch) / season_calendar.STORE).load()
        one = cal.isel(crop=cal.crop.attrs["flag_meanings"].split().index(crop))
        print(f"{days} days allowed after the usual end of the rains:")
        for s in range(2):
            cycle = one.cycle_days.values[s]
            held = np.isfinite(cycle)
            if not held.any():
                continue
            number = one.cycle_class.values[s][held]
            past = one.cycle_source.values[s][held] == season_calendar.THERMAL_PAST
            shares = ", ".join(f"{n} {(number == k).mean():.0%}" for k, n in enumerate(names, 1))
            print(
                f"  season {s + 1}, {int(held.sum()):,} cells: {shares}; no class fits "
                f"{past.mean():.0%}; median cycle {np.median(cycle[held]):.0f} days"
            )
        for place in places:
            name, lat, lon = place.split(":")
            here = one.sel(lat=float(lat), lon=float(lon), method="nearest")
            parts = []
            for s in range(2):
                if np.isnan(float(here.cycle_days[s])):
                    continue
                fits = int(here.cycle_source[s]) == season_calendar.THERMAL
                parts.append(
                    f"season {s + 1}: {names[int(here.cycle_class[s]) - 1]}, "
                    f"{float(here.cycle_days[s]):.0f} days, {'fits' if fits else 'does not fit'}"
                )
            print(f"  {name}: " + "; ".join(parts))


if __name__ == "__main__":
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    main(
        Path(sys.argv[1]),
        sys.argv[2],
        tuple(float(v) for v in sys.argv[3].split(";")),
        [int(v) for v in sys.argv[4].split(",")],
        sys.argv[5:],
    )
