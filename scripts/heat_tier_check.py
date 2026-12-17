"""Check on a dekadal cube whether the crop heat thresholds separate good years from bad.

Usage::

    uv run python scripts/heat_tier_check.py RUN_FILE [SOWING_DEKAD ...] \
        [--moderate-share 0.5] [--acute-days 5] [--biases 0 2 3] [--crop-area SPAM.csv]

Reads the ``dekads.zarr`` that ``cc4a-hazards dekads RUN_FILE`` built. For each crop with
a heat window of known timing (decision 0007), and for each sowing dekad given (default 9
and 29: late March and mid October), it places the heat window in every year, counts the
hot days in it for each tier, applies a day rule, and takes the share of years in which
the rule is met, cell by cell.

A threshold is useful where that share is neither close to one nor close to zero. So for
each crop and tier the script prints the share of land cells in which the tier is reached

- in nine years out of ten or more: there the tier is a constant, not a hazard;
- in one year out of ten or fewer: there the tier almost never happens;
- in between: there it separates years.

It prints this three times: with the temperatures as they are, and with every threshold
raised by 2 and by 3 degC. Raising a threshold by ``b`` gives the same counts as lowering
every temperature by ``b``, so the second and third show what a warm bias of that size in
the temperature source does to the result.

What this check is not:

- there is no season calendar yet, so the sowing dekad is the same everywhere in the box
  and the same every year. That is an assumption made for this check;
- without ``--crop-area``, "land cells" are all land cells of the box, including places
  where the crop is not grown. With it, each cell counts by the crop's physical area
  there, from a MapSPAM 2020 physical-area table (``spam2020V1r2_SSA_A_TA.csv``, all
  technologies, five arc-minutes): the shares become shares of the crop's area, and a
  crop without a MapSPAM code is left out. Each MapSPAM pixel's area is split equally
  between the cells whose centres lie in it;
- the day rules are the starting proposals of decision 0007, not agreed values: a tier is
  reached when at least half of the window's days are above the moderate threshold, or at
  least five days are above the severe or the extreme threshold. ``--moderate-share`` and
  ``--acute-days`` try other rules; ``--biases`` sets the threshold shifts shown.

The cube is the one the run's settings point to: since decision 0010 its maximum
temperature is corrected, if the run sets ``tmax_correction``.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray

from cc4a_hazards.config import load_run
from cc4a_hazards.crops import heat_window, load_temperature_profiles, window_thresholds
from cc4a_hazards.dekad_cube import NO_COUNT, STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.store import array_of

MODERATE_SHARE = 0.5
ACUTE_DAYS = 5
BIASES = (0.0, 2.0, 3.0)
OFTEN, SELDOM = 0.9, 0.1


def rung_at_or_below(ladder: NDArray[np.float64], threshold: float) -> int | None:
    """Return the position of the highest rung not above a threshold.

    The sources hold whole tenths of a degree, so "above 28.65" and "above 28.6" count
    the same days. A threshold between two rungs is therefore served exactly by a rung
    at the tenth below it, and otherwise by the next rung down, which counts more days.
    """
    tenths = np.floor(threshold * 10 + 1e-9) / 10
    below = np.flatnonzero(ladder <= tenths + 1e-9)
    return int(below[-1]) if below.size else None


def window_sums(
    cumulative: NDArray[np.int64], years: int, first_dekad: int, length: int
) -> NDArray[np.int64]:
    """Sum a variable over the same window of dekads in every year that holds all of it.

    ``cumulative`` is the running total along time with a zero step in front, so the sum
    of steps ``a`` to ``b`` is ``cumulative[b] - cumulative[a]``.
    """
    starts = np.arange(years) * DEKADS_PER_YEAR + first_dekad
    starts = starts[starts + length <= cumulative.shape[0] - 1]
    return cumulative[starts + length] - cumulative[starts]


WEIGHTED = "the crop's physical area (MapSPAM 2020)"
SPAM_STEP = 1 / 12
"""MapSPAM pixel size in degrees: five arc-minutes."""


def crop_area(
    path: Path, lats: NDArray[np.float64], lons: NDArray[np.float64]
) -> dict[str, NDArray[np.float64]]:
    """Return the crop's physical area, in hectares, falling to each cell, by MapSPAM code.

    ``lats`` and ``lons`` are the centres of the cells, one entry per cell.
    """
    pixel = np.floor((90 - lats) / SPAM_STEP).astype(np.int64) * 10**6 + np.floor(
        (lons + 180) / SPAM_STEP
    ).astype(np.int64)
    keys, count = np.unique(pixel, return_counts=True)
    shared = dict(zip(keys.tolist(), count.tolist(), strict=True))
    wanted = set(shared)
    areas: dict[int, dict[str, float]] = {}
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = int(np.floor((90 - float(row["y"])) / SPAM_STEP)) * 10**6 + int(
                np.floor((float(row["x"]) + 180) / SPAM_STEP)
            )
            if key in wanted:
                areas[key] = {k[:-2]: float(v) for k, v in row.items() if k.endswith("_a")}
    codes = sorted({code for values in areas.values() for code in values})
    out = {}
    for code in codes:
        out[code] = np.array([areas.get(int(k), {}).get(code, 0.0) / shared[int(k)] for k in pixel])
    return out


def main(argv: list[str]) -> int:
    """Print the table."""
    parser = argparse.ArgumentParser(prog="heat_tier_check.py")
    parser.add_argument("run_file", type=Path)
    parser.add_argument("sowings", type=int, nargs="*", default=[9, 29])
    parser.add_argument("--moderate-share", type=float, default=MODERATE_SHARE)
    parser.add_argument("--acute-days", type=int, default=ACUTE_DAYS)
    parser.add_argument("--biases", type=float, nargs="+", default=list(BIASES))
    parser.add_argument("--crop-area", type=Path, default=None)
    args = parser.parse_args(argv[1:])
    cfg = load_run(args.run_file)
    sowings = args.sowings or [9, 29]
    moderate_share, acute_days, biases = args.moderate_share, args.acute_days, args.biases
    directory = output_dir(cfg, get_stage("dekads"))
    if not is_complete(directory):
        print(f"run 'cc4a-hazards dekads {args.run_file}' first", file=sys.stderr)
        return 1
    group = zarr.open_group(directory / STORE, mode="r")
    ladder = np.asarray(array_of(group, "threshold")[:], dtype=np.float64)
    valid = np.asarray(array_of(group, "tmax_valid_days")[:]).astype(np.int64)
    land = valid.sum(axis=0) > 0
    hot = array_of(group, "hot_days")
    years = cfg.last_year - cfg.first_year + 1
    zero = np.zeros((1, int(land.sum())), dtype=np.int64)
    days_running = np.concatenate([zero, np.cumsum(valid[:, land], axis=0)])
    cache: dict[int, NDArray[np.int64]] = {}
    areas: dict[str, NDArray[np.float64]] = {}
    if args.crop_area:
        lat_axis = np.asarray(array_of(group, "lat")[:], dtype=np.float64)
        lon_axis = np.asarray(array_of(group, "lon")[:], dtype=np.float64)
        grid_lat, grid_lon = np.meshgrid(lat_axis, lon_axis, indexing="ij")
        areas = crop_area(args.crop_area, grid_lat[land], grid_lon[land])

    def running(rung: int) -> NDArray[np.int64]:
        if rung not in cache:
            counts = np.asarray(hot[:, rung])[:, land].astype(np.int64)
            counts[counts == NO_COUNT] = 0
            cache[rung] = np.concatenate([zero, np.cumsum(counts, axis=0)])
        return cache[rung]

    print(
        f"{cfg.name}: {cfg.first_year} to {cfg.last_year}, {int(land.sum())} land cells. "
        f"Share of {WEIGHTED if areas else 'land cells'}"
        f" (%) in which the tier is reached in at least "
        f"{OFTEN:.0%} of years / in between / in at most {SELDOM:.0%}."
    )
    print(
        f"Rules: moderate, at least {moderate_share:.0%} of the window's days above the "
        f"threshold; severe and extreme, at least {acute_days} days above it."
    )
    header = "   ".join(f"{'as is' if b == 0 else f'+{b:g} degC':^17}" for b in biases)
    print(f"\n{'crop':<18} {'sown':>4} {'window':>9} {'tier':<9} {'degC':>6}   {header}")
    for crop, stages in load_temperature_profiles().items():
        weight = np.ones(int(land.sum()))
        if areas:
            code = stages[0].mapspam_code
            if code is None or code not in areas or areas[code].sum() == 0:
                continue
            weight = areas[code]
        window = heat_window(crop)
        tiers = window_thresholds(crop)
        if window.start_min is None or window.start_max is None or tiers is None:
            continue
        longest = window.days_max or window.days_min
        assert window.days_min is not None
        assert longest is not None
        offset = round((window.start_min + window.start_max) / 2 / 10)
        length = max(1, round((window.days_min + longest) / 2 / 10))
        for sowing in sowings:
            first = sowing - 1 + offset
            days = window_sums(days_running, years, first, length)
            for tier, threshold in (
                ("moderate", tiers.moderate),
                ("severe", tiers.severe),
                ("extreme", tiers.extreme),
            ):
                if threshold is None:
                    continue
                cells = []
                for bias in biases:
                    rung = rung_at_or_below(ladder, threshold + bias)
                    if rung is None or abs(ladder[rung] - (threshold + bias)) > 0.3:
                        cells.append(f"{'no rung':^17}")
                        continue
                    above = window_sums(running(rung), years, first, length)
                    if tier == "moderate":
                        reached = above >= moderate_share * days
                    else:
                        reached = above >= acute_days
                    share = reached.mean(axis=0)
                    often = float(weight[share >= OFTEN].sum() / weight.sum()) * 100
                    seldom = float(weight[share <= SELDOM].sum() / weight.sum()) * 100
                    between = max(100 - often - seldom, 0.0)
                    cells.append(f"{often:5.1f}/{between:5.1f}/{seldom:5.1f}")
                span = f"{first + 1}+{length}"
                print(
                    f"{crop:<18} {sowing:>4} {span:>9} {tier:<9} {threshold:>6g}   "
                    + "   ".join(cells)
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
