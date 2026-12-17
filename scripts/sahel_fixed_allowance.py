r"""What the allowance after the rains does to the Sahel's fixed-length sorghum and millet.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/sahel_fixed_allowance.py RUN_FILE [DAYS ...]

Decision 0013 capped the fixed Sahel lengths (sorghum 95 days, pearl millet 90) at the
usual end of the rains plus 15 days, and never below 60 days; decision 0021 moved the
cap to 45 days, as for the maturity classes (decision 0018). For the cells where the
calendar used the Sahel rule, this
prints, for each allowance, the median length, its 5th to 95th percentile and the
share of cells cut short. It reads the run's calendar and changes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import xarray as xr

from cc4a_hazards.config import load_run
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.season_calendar import MIN_TO_FLOWER, SAHEL_FIXED
from cc4a_hazards.season_calendar import STORE as CALENDAR_STORE
from cc4a_hazards.stages import get_stage

CROPS = {"sorghum": 95, "pearl_millet": 90}


def main(run_file: Path, allowances: list[int]) -> None:
    cfg = load_run(run_file)
    directory = output_dir(cfg, get_stage("calendar"))
    if not is_complete(directory):
        raise SystemExit(f"run the calendar stage first: {directory} is not complete")
    cal = xr.open_zarr(directory / CALENDAR_STORE)
    crops = cal.crop.attrs["flag_meanings"].split()
    room = (cal.cessation.isel(season=0) - cal.sowing.isel(season=0)).values
    print(f"run {cfg.name}")
    for crop, days in CROPS.items():
        rule = cal.cycle_source.isel(crop=crops.index(crop), season=0).values == SAHEL_FIXED
        print(f"{crop}, {days} days, {int(rule.sum()):,} cells under the Sahel rule")
        for allowed in allowances:
            length = np.maximum(np.minimum(days, room[rule] + allowed), MIN_TO_FLOWER)
            low, mid, high = np.percentile(length, [5, 50, 95])
            print(
                f"  {allowed} days after the rains: median {mid:.0f} ({low:.0f} to {high:.0f}), "
                f"cut short in {(length < days).mean():.0%}"
            )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), [int(v) for v in sys.argv[2:]] or [15, 30, 45])
