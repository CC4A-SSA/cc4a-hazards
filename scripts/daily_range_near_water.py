r"""How the daily temperature range of the source shrinks towards water.

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/daily_range_near_water.py RUN_FILE \
        [NAME:LAT:LON ...]

In CHIRTS-ERA5 the daily minimum is the daily maximum less ERA5's daily range. ERA5's
cells are about 30 km wide, so near the sea or a lake its range is partly that of
water. This script reads the daily copies of a run (stages ``acquire`` and
``acquire-tmin``) and prints, for one year:

1. the mean daily range (maximum less minimum) of the cells, grouped by their
   distance from the nearest cell without temperature, which is how the sea shows in
   the source;
2. the number of cells whose mean range is under 5, 6 and 7 degC, and how many of
   them lie within four cells of a cell without temperature;
3. for each place given, the source's mean maximum, minimum and range over the whole
   record, the cell's offset (stage ``tmax-offset``), and the degree days above 10 and
   30 degC a year with the minimum as it is and lowered by 2 and 4 degC.

Lakes hold temperature in the source, so the distance does not see them. Cells are
counted equally. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import xarray as xr
from scipy import ndimage

from cc4a_hazards import degree_days
from cc4a_hazards.acquire import STORE as DAILY_STORE
from cc4a_hazards.acquire import TMIN_STORE
from cc4a_hazards.config import RunConfig, load_run
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.tmax_offset import STORE as OFFSET_STORE

YEAR = "2019"
NEAR_CELLS = 4
BANDS = ((1, 1), (2, 2), (3, 4), (5, 8), (9, 20), (21, 100_000))
LOWERED = (0.0, 2.0, 4.0)


def _open(cfg: RunConfig, stage: str, name: str) -> xr.Dataset:
    directory = output_dir(cfg, get_stage(stage))
    if not is_complete(directory):
        raise SystemExit(f"run the {stage} stage first: {directory} is not complete")
    opened: xr.Dataset = xr.open_zarr(directory / name)
    return opened


def main(run_file: Path, places: list[str]) -> None:
    cfg = load_run(run_file)
    day = _open(cfg, "acquire", DAILY_STORE)
    night = _open(cfg, "acquire-tmin", TMIN_STORE)
    spread = (day.tmax.sel(time=YEAR).mean("time") - night.tmin.sel(time=YEAR).mean("time")).values
    held = np.isfinite(spread)
    distance = ndimage.distance_transform_edt(held)
    print(f"run {cfg.name}, {YEAR}: {int(held.sum()):,} cells with temperature")
    print("mean daily range by distance from the nearest cell without temperature:")
    for low, high in BANDS:
        band = held & (distance >= low) & (distance < high + 1)
        if not band.any():
            continue
        label = f"{low}" if low == high else f"{low} to {high}" if high < 1000 else f"{low} or more"
        print(
            f"  {label:>10} cells: {int(band.sum()):>6,} cells, median range "
            f"{np.median(spread[band]):.1f} degC, under 6 degC in "
            f"{100 * (spread[band] < 6).mean():.0f} %"
        )
    for limit in (5, 6, 7):
        narrow = held & (spread < limit)
        near = narrow & (distance <= NEAR_CELLS)
        print(
            f"range under {limit} degC: {int(narrow.sum()):,} cells "
            f"({100 * narrow.sum() / held.sum():.1f} %), {int(near.sum()):,} of them within "
            f"{NEAR_CELLS} cells of a cell without temperature"
        )
    if not places:
        return
    offsets = _open(cfg, "tmax-offset", OFFSET_STORE).offset
    for place in places:
        name, lat, lon = place.split(":")
        where = {"lat": float(lat), "lon": float(lon)}
        tmax = day.tmax.sel(where, method="nearest").load()
        tmin = night.tmin.sel(where, method="nearest").load().values
        offset = float(offsets.sel(where, method="nearest"))
        years = tmax.size / 365.25
        print(
            f"{name} (cell {float(tmax.lat):.3f}, {float(tmax.lon):.3f}): source maximum "
            f"{np.nanmean(tmax.values):.1f}, minimum {np.nanmean(tmin):.1f}, range "
            f"{np.nanmean(tmax.values - tmin):.1f} degC; offset {offset:.2f} degC"
        )
        for lowered in LOWERED:
            above = [
                float(
                    np.nansum(degree_days.above(tmin - offset - lowered, tmax.values - offset, b))
                )
                / years
                for b in (10.0, 30.0)
            ]
            print(
                f"  minimum lowered by {lowered:.0f} degC: {above[0]:,.0f} degree days above "
                f"10 degC a year, {above[1]:,.0f} above 30 degC"
            )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2:])
