r"""Compare a crop's heat tiers before and after a change of thresholds, season by season.

Usage::

    uv run python scripts/heat_tier_change.py RUN_FILE --crop-area SPAM.csv \\
        --tiers pearl_millet=36,39.5,43 sorghum=32.5,34.75,37 [--sowings 9 29]

For each crop named in ``--tiers``, the heat window, the sowing dekads and the day rules
are those of ``heat_tier_check.py`` (decision 0007's proposals: moderate when at least
half of the window's days are above the threshold, severe and extreme when at least five
are; ``--moderate-share`` and ``--moderate-min-days`` change the moderate rule, and
``--guard`` counts severe and extreme only in seasons that also meet moderate). The old
thresholds are those of the crop table in the package; the new ones are
given here, as daily maximum temperature in degC. The table itself is not changed.

Each season-year of each cell gets the highest tier it reaches: none, moderate, severe or
extreme. The script prints, for old and new thresholds:

- the share of cells whose tier never changes from one season to the next, and at which
  tier it stays;
- the share of season-years at each tier;

each over all land cells and over the crop's physical area in MapSPAM 2020. With
``--onset`` and ``--cell-tiers OUT.npz`` it also writes each cell's tier and degree days
in every season year (row ``i`` is the year ``first_year + i``; -1 where no season
began), for ``tier_table_by_unit.py``. It flags
results that look implausible: a tier reached in nearly every season over most of the
crop's area, a tier never reached, or a tier that never changes on most of the area.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

import numpy as np
import zarr
from heat_tier_check import ACUTE_DAYS, MODERATE_SHARE, crop_area, rung_at_or_below, window_sums
from numpy.typing import NDArray

from cc4a_hazards.config import RunConfig, load_run
from cc4a_hazards.crops import heat_window, load_temperature_profiles, window_thresholds
from cc4a_hazards.dekad_cube import NO_COUNT, STORE
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage
from cc4a_hazards.store import array_of

LEVELS = ("none", "moderate", "severe", "extreme")
NEARLY_ALL = 0.9


def _degree_days(
    ladder: NDArray[np.float64],
    base: float | None,
    running: Callable[[int], NDArray[np.int64]],
    sums: Callable[[NDArray[np.int64]], NDArray[np.int64]],
) -> NDArray[np.float64]:
    """Return degree days above the base in each season-year's window, from the ladder.

    The sum over days of the daily maximum less the base, where above it, equals the
    integral over temperature of the number of days above each temperature. It is
    taken over the rungs from the base up, each count times the spacing to the next
    rung (half a degree for the last).
    """
    assert base is not None
    start = rung_at_or_below(ladder, base)
    assert start is not None
    total: NDArray[np.float64] | None = None
    for k in range(start, ladder.size):
        step = (ladder[k + 1] - ladder[k]) if k + 1 < ladder.size else 0.5
        part = sums(running(k)).astype(np.float64) * step
        total = part if total is None else total + part
    assert total is not None
    return total


MIN_COUNTRY_HA = 1000.0
"""A country is reported on its own when the crop covers at least this much of it in the box."""


def countries(path: Path, lats: NDArray[np.float64], lons: NDArray[np.float64]) -> NDArray[np.str_]:
    """Return the country (ISO 3166 alpha-3, from MapSPAM) of the pixel each cell falls in."""
    import csv

    step = 1 / 12
    key = np.floor((90 - lats) / step).astype(np.int64) * 10**6 + np.floor(
        (lons + 180) / step
    ).astype(np.int64)
    wanted = set(key.tolist())
    found: dict[int, str] = {}
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            k = int(np.floor((90 - float(row["y"])) / step)) * 10**6 + int(
                np.floor((float(row["x"]) + 180) / step)
            )
            if k in wanted:
                found[k] = row["iso3"]
    return np.array([found.get(int(k), "-") for k in key])


def _onset_dekads(cfg: RunConfig, land: NDArray[np.bool_]) -> NDArray[np.int64]:
    """Return the dekad of each year's onset of the first season, counted from the run's start.

    One row per season year of the ``onset`` stage, -1 where no season began. The first
    season is the only one for one-season cells, and the first (long rains) for others.
    """
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        raise SystemExit(f"run 'cc4a-hazards onset' for {cfg.name} first")
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    years = np.asarray(array_of(group, "year")[:], dtype=np.int64)
    days = np.asarray(array_of(group, "onset")[:, 0], dtype=np.int64)[:, land]
    out = np.full(days.shape, -1, dtype=np.int64)
    for i, year in enumerate(years):
        ok = days[i] != NO_DATE
        dates = np.datetime64(f"{year}-01-01") + days[i][ok].astype("timedelta64[D]")
        out[i, ok] = dekad_index_from(dates, cfg.first_year)
    # Season years start a year after the run, so pad the first row away.
    pad = np.full((int(years[0]) - cfg.first_year, days.shape[1]), -1, dtype=np.int64)
    return np.concatenate([pad, out]) if pad.size else out


def dekad_index_from(dates: NDArray[np.datetime64], first_year: int) -> NDArray[np.int64]:
    """Return the dekad of each date, counted from 1 January of ``first_year``, from 0."""
    year = dates.astype("datetime64[Y]").astype(int) + 1970
    month = dates.astype("datetime64[M]").astype(int) % 12
    day = (dates - dates.astype("datetime64[M]").astype("datetime64[D]")).astype(int)
    return np.asarray(
        (year - first_year) * 36 + month * 3 + np.minimum(day // 10, 2), dtype=np.int64
    )


def main(argv: list[str]) -> int:
    """Print the comparison."""
    parser = argparse.ArgumentParser(prog="heat_tier_change.py")
    parser.add_argument("run_file", type=Path)
    parser.add_argument("--crop-area", type=Path, required=True)
    parser.add_argument("--tiers", nargs="+", required=True)
    parser.add_argument("--sowings", type=int, nargs="+", default=[9, 29])
    parser.add_argument("--moderate-share", type=float, default=MODERATE_SHARE)
    parser.add_argument("--moderate-min-days", type=int, default=0)
    parser.add_argument("--guard", action="store_true")
    parser.add_argument("--onset", action="store_true")
    parser.add_argument("--by-country", action="store_true")
    parser.add_argument("--cell-tiers", type=Path, default=None)
    args = parser.parse_args(argv[1:])
    new_tiers = {
        name: tuple(float(v) for v in values.split(","))
        for name, values in (item.split("=") for item in args.tiers)
    }
    cfg = load_run(args.run_file)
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
    lat = np.asarray(array_of(group, "lat")[:], dtype=np.float64)
    lon = np.asarray(array_of(group, "lon")[:], dtype=np.float64)
    grid_lat, grid_lon = np.meshgrid(lat, lon, indexing="ij")
    areas = crop_area(args.crop_area, grid_lat[land], grid_lon[land])
    country = (
        countries(args.crop_area, grid_lat[land], grid_lon[land])
        if args.by_country
        else np.array(["all"] * int(land.sum()))
    )
    onset_dekad = _onset_dekads(cfg, land) if args.onset else None

    cache: dict[int, NDArray[np.int64]] = {}

    def running(rung: int) -> NDArray[np.int64]:
        if rung in cache:
            return cache[rung]
        counts = np.asarray(hot[:, rung])[:, land].astype(np.int64)
        counts[counts == NO_COUNT] = 0
        cache[rung] = np.concatenate([zero, np.cumsum(counts, axis=0)])
        return cache[rung]

    profiles = load_temperature_profiles()
    print(
        f"{cfg.name}: {cfg.first_year} to {cfg.last_year}, {int(land.sum())} land cells, "
        "corrected maximum temperature. Day rules: moderate, at least "
        f"{args.moderate_share:.0%} of the window's days above (rounded up, at least "
        f"{args.moderate_min_days} days); severe and extreme, at least {ACUTE_DAYS} days above"
        f"{'; severe and extreme count only where moderate is met' if args.guard else ''}."
    )
    flags: list[str] = []
    saved: dict[str, NDArray[np.generic]] = {
        "lat": grid_lat[land],
        "lon": grid_lon[land],
        "first_year": np.array(cfg.first_year),
    }
    for crop, new in new_tiers.items():
        stages = profiles[crop]
        window = heat_window(crop)
        old_tiers = window_thresholds(crop)
        assert old_tiers is not None
        assert window.start_min is not None
        assert window.start_max is not None
        assert window.days_min is not None
        old = (old_tiers.moderate, old_tiers.severe, old_tiers.extreme)
        code = stages[0].mapspam_code
        weight = areas.get(code or "", np.zeros(int(land.sum())))
        offset = round((window.start_min + window.start_max) / 2 / 10)
        longest = window.days_max or window.days_min
        length = max(1, round((window.days_min + longest) / 2 / 10))
        windows: list[
            tuple[str, Callable[[NDArray[np.int64]], NDArray[np.int64]], NDArray[np.bool_]]
        ] = []
        if onset_dekad is not None:
            starts = onset_dekad + offset
            usable = (onset_dekad >= 0) & (starts + length <= days_running.shape[0] - 1)
            safe = np.where(usable, starts, 0)
            cells = np.arange(starts.shape[1])[None, :]

            def gathered(
                cum: NDArray[np.int64],
                safe: NDArray[np.int64] = safe,
                cells: NDArray[np.int64] = cells,
                length: int = length,
            ) -> NDArray[np.int64]:
                return np.asarray(cum[safe + length, cells] - cum[safe, cells], dtype=np.int64)

            windows.append(
                (
                    f"window from each year's rainfall onset (+{offset} dekads, {length} long)",
                    gathered,
                    usable,
                )
            )
        else:
            for sowing in args.sowings:
                first = sowing - 1 + offset
                count = window_sums(days_running, years, first, length).shape[0]

                def fixed(
                    cum: NDArray[np.int64], first: int = first, length: int = length
                ) -> NDArray[np.int64]:
                    return window_sums(cum, years, first, length)

                windows.append(
                    (
                        f"sown in dekad {sowing}, window dekads {first + 1} to {first + length}",
                        fixed,
                        np.ones((count, int(land.sum())), dtype=bool),
                    )
                )
        for title, sums, usable in windows:
            days = sums(days_running)
            print(f"\n{crop}, {title}")
            print(f"  crop area in the box: {weight.sum():,.0f} ha (MapSPAM 2020, {code})")
            if onset_dekad is not None:
                no_season = 100 * float(
                    (weight[None, :] * ~usable).sum() / (weight.sum() * usable.shape[0])
                )
                print(
                    "  season-years without a season (rains did not begin, or out of the "
                    f"record), share of crop area: {no_season:.1f} %"
                )
            moderate_need = np.maximum(
                np.ceil(args.moderate_share * days - 1e-9), args.moderate_min_days
            )
            for label, tiers in (("old", old), ("new", new)):
                level = np.zeros(days.shape, dtype=np.int64)
                reached: dict[int, NDArray[np.bool_]] = {}
                for k, threshold in enumerate(tiers, start=1):
                    if threshold is None:
                        continue
                    rung = rung_at_or_below(ladder, threshold)
                    if (
                        rung is None
                        or abs(ladder[rung] - np.floor(threshold * 10 + 1e-9) / 10) > 1e-6
                    ):
                        print(f"  {label}: no rung for {threshold} degC", file=sys.stderr)
                        return 1
                    above = sums(running(rung))
                    reached[k] = above >= (moderate_need if k == 1 else ACUTE_DAYS)
                moderate = reached.get(1, np.zeros(days.shape, dtype=bool))
                demoted = np.zeros(days.shape, dtype=bool)
                for k in (1, 2, 3):
                    if k not in reached:
                        continue
                    met = reached[k]
                    if args.guard and k > 1:
                        demoted |= met & ~moderate
                        met = met & moderate
                    level[met] = k
                degree_days = _degree_days(ladder, tiers[0], running, sums)
                if args.cell_tiers is not None and onset_dekad is not None:
                    saved[f"{crop}_level_{label}"] = np.where(usable, level, -1).astype(np.int8)
                    saved[f"{crop}_dd_{label}"] = np.where(usable, degree_days, np.nan).astype(
                        np.float32
                    )
                    saved[f"{crop}_weight"] = weight.astype(np.float32)
                first_level = np.take_along_axis(level, np.argmax(usable, axis=0)[None, :], axis=0)[
                    0
                ]
                constant = (
                    np.where(usable, level, first_level[None, :]) == first_level[None, :]
                ).all(axis=0)
                text = "/".join(f"{t:g}" for t in tiers if t is not None)
                print(f"  {label} tiers {text} degC")
                groups = [("all", np.ones(country.size, dtype=bool))]
                if args.by_country:
                    present = sorted(
                        set(country[weight > 0].tolist()),
                        key=lambda c: -weight[country == c].sum(),
                    )
                    groups += [
                        (c, country == c)
                        for c in present
                        if weight[country == c].sum() >= MIN_COUNTRY_HA
                    ]
                for group_name, members in groups:
                    for name, w in (
                        ("land cells", np.ones_like(weight) * members),
                        ("crop area", weight * members),
                    ):
                        if w.sum() == 0 or (
                            args.by_country and group_name != "all" and name == "land cells"
                        ):
                            continue
                        ww = w[None, :] * usable
                        total = ww.sum()
                        same = 100 * w[constant].sum() / w.sum()
                        seasons = [100 * float((ww * (level == k)).sum() / total) for k in range(4)]
                        cut = 100 * float((ww * demoted).sum() / total)
                        dd = [
                            float((ww * degree_days * (level == k)).sum())
                            / float((ww * (level == k)).sum())
                            if float((ww * (level == k)).sum()) > 0
                            else float("nan")
                            for k in range(4)
                        ]
                        tag = f"{group_name}, {name}" if args.by_country else name
                        print(
                            f"    {tag:<26} seasons none/mod/sev/ext {seasons[0]:5.1f} "
                            f"{seasons[1]:5.1f} {seasons[2]:5.1f} {seasons[3]:5.1f} %; "
                            f"never changes {same:5.1f} %"
                            + (f"; guard demotes {cut:.1f} %" if args.guard else "")
                        )
                        print(
                            f"    {'':<26} degree days above {tiers[0]:g}: "
                            + ", ".join(f"{LEVELS[k]} {dd[k]:.1f}" for k in range(4))
                        )
                        where = f"{crop} ({title.split(',')[0]}), {label}, {group_name}:"
                        if name == "crop area":
                            reach = [
                                100 * float((ww * (level >= k)).sum() / total) for k in (1, 2, 3)
                            ]
                            for k, share in zip((1, 2, 3), reach, strict=True):
                                if share == 0:
                                    flags.append(f"{where} {LEVELS[k]} never reached on crop area")
                                elif share > 100 * NEARLY_ALL:
                                    flags.append(
                                        f"{where} {LEVELS[k]} or worse in {share:.0f} % "
                                        "of season-years"
                                    )
                            if same > 100 * NEARLY_ALL:
                                flags.append(
                                    f"{where} tier never changes on {same:.0f} % of crop area"
                                )
                            if (
                                not args.guard
                                and seasons[2] + seasons[3] > seasons[1]
                                and seasons[2] > 0
                            ):
                                flags.append(f"{where} severe or extreme more often than moderate")
                            known = [d for d in dd if not np.isnan(d)]
                            if not all(a <= b for a, b in pairwise(known)):
                                flags.append(f"{where} degree days do not rise with the tier")
    if args.cell_tiers is not None:
        np.savez_compressed(args.cell_tiers, **saved)
        print(f"\nPer-cell tiers written to {args.cell_tiers}")
    print("\nFlags:")
    for flag in flags or ["none"]:
        print(f"  {flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
