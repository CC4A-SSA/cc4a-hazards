r"""Print a run's season calendar at named places, and summarise a crop's cycle length.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/calendar_at_places.py RUN_FILE CROP \
        [NAME:LAT:LON ...]

For each place: the cell's mean temperature (from the dekadal cube), the number of
rainy seasons, and for each season the usual onset, the day of sowing and the usual
cessation (days after 1 January), the crop's cycle length, the rule that set it, the
maturity class where the crop has classes, and the heat window (days from sowing to
its start, and its length). Then, over all cells with a first season: the spread of the
cycle length, the cells without a cycle, the length by rule (with the flowering day
under the photoperiod rule), the cells and length by maturity class, and the share of
cells in which the
cycle runs more than 30 days past the usual end of the rains.

Cells are counted equally: no weighting by crop area. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import xarray as xr

from cc4a_hazards.config import load_run
from cc4a_hazards.dekad_cube import STORE as DEKAD_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.season_calendar import STORE as CALENDAR_STORE
from cc4a_hazards.stages import get_stage

KENYA = (
    "Kitale:1.02:35.00",
    "Eldoret:0.52:35.27",
    "Nakuru:-0.30:36.07",
    "Kakamega:0.28:34.75",
    "Embu:-0.53:37.45",
    "Machakos:-1.52:37.26",
    "Kitui:-1.37:38.01",
    "Kisumu:-0.10:34.75",
    "Kilifi:-3.63:39.85",
    "Garissa:-0.45:39.65",
)
LONGER_BY = 30


def _classes(comment: str, crop: str) -> list[str]:
    """Return a crop's maturity classes, shortest first, from the calendar's own note."""
    for part in comment.split("; "):
        if part.startswith(f"{crop}: "):
            return [item.split(" ", 1)[1] for item in part.split(": ", 1)[1].split(", ")]
    return []


def main(run_file: Path, crop: str, places: tuple[str, ...]) -> None:
    cfg = load_run(run_file)
    stores = {}
    for stage, name in (("calendar", CALENDAR_STORE), ("dekads", DEKAD_STORE)):
        directory = output_dir(cfg, get_stage(stage))
        if not is_complete(directory):
            raise SystemExit(f"run the {stage} stage first: {directory} is not complete")
        stores[stage] = xr.open_zarr(directory / name)
    cal, cube = stores["calendar"], stores["dekads"]
    crops = cal.crop.attrs["flag_meanings"].split()
    rules = cal.cycle_source.attrs["flag_meanings"].split()
    if crop not in crops:
        raise SystemExit(f"unknown crop '{crop}'; the calendar holds: {', '.join(crops)}")
    one = cal.isel(crop=crops.index(crop))
    classes = _classes(cal.cycle_class.attrs.get("classes", ""), crop)
    days = cube.tmax_valid_days.sum("time")
    mean_t = (cube.tmax_sum.sum("time") + cube.tmin_sum.sum("time")) / (2 * days)
    print(f"run {cfg.name}, {crop}")
    print(
        f"{'place':<12} {'mean T':>6} {'seasons':>7}  "
        "season: onset, sowing, cessation, cycle (rule), heat"
    )
    for place in places:
        name, lat, lon = place.split(":")
        here = one.sel(lat=float(lat), lon=float(lon), method="nearest")
        temp = float(mean_t.sel(lat=float(lat), lon=float(lon), method="nearest"))
        parts = []
        for s in range(2):
            if np.isnan(float(here.onset[s])):
                continue
            rule = rules[int(here.cycle_source[s])]
            if classes and int(here.cycle_class[s]):
                rule += f", {classes[int(here.cycle_class[s]) - 1]}"
            cycle = float(here.cycle_days[s])
            length = "none" if np.isnan(cycle) else f"{cycle:.0f}"
            heat = (
                ""
                if np.isnan(cycle)
                else f", heat {float(here.heat_start[s]):.0f}+{float(here.heat_days[s]):.0f}"
            )
            parts.append(
                f"{s + 1}: {float(here.onset[s]):.0f}, {float(here.sowing[s]):.0f}, "
                f"{float(here.cessation[s]):.0f}, "
                f"{length} ({rule}){heat}"
            )
        print(f"{name:<12} {temp:6.1f} {int(here.seasons):7d}  " + "; ".join(parts))
    cycle = one.cycle_days.isel(season=0).values
    held = np.isfinite(cycle)
    rains = (one.cessation.isel(season=0) - one.sowing.isel(season=0)).values
    low, mid, high = np.percentile(cycle[held], [5, 50, 95])
    print(f"first season, {int(held.sum()):,} cells with a cycle")
    print(f"  cycle length, days: median {mid:.0f}, 5th to 95th percentile {low:.0f} to {high:.0f}")
    seasonal = np.isfinite(one.onset.isel(season=0).values)
    source = one.cycle_source.isel(season=0).values
    no_temperature = cube.tmax_valid_days.isel(time=0).values == 0
    without = seasonal & ~held
    print(
        f"  cells with a season and no cycle: {int(without.sum()):,}, "
        f"{int((without & no_temperature).sum()):,} of them without temperature data"
    )
    for code, rule in enumerate(rules):
        chosen = held & (source == code)
        if not chosen.any():
            continue
        low, mid, high = np.percentile(cycle[chosen], [5, 50, 95])
        line = (
            f"  {rule}: {int(chosen.sum()):,} cells, cycle {mid:.0f} days ({low:.0f} to {high:.0f})"
        )
        if rule == "photoperiod":
            flowering = (one.sowing + one.heat_start).isel(season=0).values[chosen]
            low, mid, high = np.percentile(flowering, [5, 50, 95])
            line += f"; flowering on day {mid:.0f} ({low:.0f} to {high:.0f})"
        if rule == "sahel_fixed":
            line += f"; cut short by the end of the rains in {(cycle[chosen] < high).mean():.0%}"
        print(line)
    number = one.cycle_class.isel(season=0).values
    for k, name in enumerate(classes, 1):
        chosen = held & (number == k)
        if not chosen.any():
            print(f"  class {name}: no cell")
            continue
        low, mid, high = np.percentile(cycle[chosen], [5, 50, 95])
        print(
            f"  class {name}: {int(chosen.sum()):,} cells ({chosen.sum() / held.sum():.0%}), "
            f"cycle {mid:.0f} days ({low:.0f} to {high:.0f})"
        )
    longer = (cycle - rains)[held & np.isfinite(rains)] > LONGER_BY
    print(
        f"  cycle runs more than {LONGER_BY} days past the usual end of the rains: "
        f"{longer.mean():.0%}"
    )


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], tuple(sys.argv[3:]) or KENYA)
