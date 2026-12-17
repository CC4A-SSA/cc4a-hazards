r"""How much the rainfall onset of a cell moves from year to year (decision 0016).

Usage::

    CC4A_HAZARDS_DATA=... uv run python scripts/onset_spread.py RUN_FILE

Reads the output of the ``onset`` stage for the run and prints, for each season,
over the land cells with an onset in at least 20 years:

1. the spread of the onset between years in a cell: its standard deviation, the
   range from its 10th to its 90th percentile, and the share of season-years more
   than 20 days from the cell's median onset, and more than 20 days after it;
2. the share of season-years in which no season began;
3. the median of the years' onsets less the climatological start of the season
   (``mean_start``), the two ways of saying where a season usually starts;
4. the trend of the onset over the years, by least squares, in days per decade.

Cells are counted equally: no weighting by crop area. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage

MIN_YEARS = 20
FAR_DAYS = 20
Array = NDArray[np.float64]


def _quartiles(values: Array) -> str:
    low, mid, high = np.percentile(values, [25, 50, 75])
    return f"{mid:.0f} (middle half {low:.0f} to {high:.0f})"


def _trend(years: Array, onset: Array) -> Array:
    """Return the least-squares slope of onset on year in each cell, in days per decade."""
    ok = np.isfinite(onset)
    n = ok.sum(axis=0)
    x = np.where(ok, years[:, None], 0.0)
    y = np.where(ok, onset, 0.0)
    x_mean, y_mean = x.sum(axis=0) / n, y.sum(axis=0) / n
    dx = np.where(ok, years[:, None] - x_mean, 0.0)
    slope: Array = (dx * (y - y_mean)).sum(axis=0) / (dx * dx).sum(axis=0)
    return slope * 10


def main(run_file: Path) -> None:
    cfg = load_run(run_file)
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        raise SystemExit(f"run the onset stage first: {directory} is not complete")
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    years = np.asarray(store.array_of(group, "year")[:], dtype=np.float64)
    onsets = np.asarray(store.array_of(group, "onset")[:], dtype=np.float64)
    starts = np.asarray(store.array_of(group, "mean_start")[:], dtype=np.float64)
    onsets[onsets == NO_DATE] = np.nan
    starts[starts == NO_DATE] = np.nan
    print(f"run {cfg.name}: season years {int(years[0])} to {int(years[-1])}")
    for season in range(onsets.shape[1]):
        cube = onsets[:, season]
        enough = np.isfinite(cube).sum(axis=0) >= MIN_YEARS
        if not enough.any():
            print(f"season {season + 1}: no cell with an onset in {MIN_YEARS} years")
            continue
        onset = cube[:, enough]
        median = np.nanmedian(onset, axis=0)
        low, high = np.nanpercentile(onset, [10, 90], axis=0)
        found = np.isfinite(onset)
        far = np.abs(onset - median)[found] > FAR_DAYS
        shift = median - starts[season][enough]
        shift = shift[np.isfinite(shift)]
        slope = _trend(years, onset)
        print(f"season {season + 1}: {int(enough.sum()):,} cells")
        print(
            f"  standard deviation of onset, days: {_quartiles(np.nanstd(onset, axis=0, ddof=1))}"
        )
        print(f"  10th to 90th percentile, days: {_quartiles(high - low)}")
        print(f"  season-years more than {FAR_DAYS} days from the median: {far.mean():.0%}")
        late = (onset - median)[found] > FAR_DAYS
        print(f"  season-years with an onset more than {FAR_DAYS} days late: {late.mean():.0%}")
        print(f"  season-years with no onset: {1 - found.mean():.0%}")
        print(f"  median onset less climatological start, days: {_quartiles(shift)}")
        print(
            f"  cells where the two differ by more than 10 days: {(np.abs(shift) > 10).mean():.0%}"
        )
        print(f"  trend, days per decade: {_quartiles(slope)}")
        print(f"  cells with a trend beyond 5 days per decade: {(np.abs(slope) > 5).mean():.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
