r"""Fit the delay between the usual rainfall onset and sowing to trial planting dates.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with pyarrow --with pandas --with rasterio \
        --with matplotlib --with xarray --with netcdf4 python scripts/fit_sowing_delay.py \
        ERA_COMPILED.parquet GGCMI_DIR SPAM_PHYS_AREA.csv RUN_FILE [RUN_FILE ...]

Decision 0020. Trials are sown later after the onset where the rains last longer
(``planting_dates_against_onset.py``). This script fits how much later.

The planting events are those of ``planting_dates_against_onset.py``: rain-fed cereal
and legume trials in ERA, planting known to within 7 days, one event per site and
date. Each event is matched to the nearer of its cell's rainy seasons. Its gap is
planting less the usual onset of that season (the median of the years' onsets), and
its season length is the median over the years of cessation less onset.

Sites, not events, are fitted: each site and season counts once, with the median of
its gaps, so that a site with many trials does not outweigh the others. Four rules:

- ``none``: sowing at the usual onset (the calendar as it is);
- ``constant``: one delay everywhere, the median gap;
- ``line``: ``delay = max(0, a + b * length)``;
- ``hinge``: ``delay = b * max(0, length - start)``.

The line and the hinge are fitted by least absolute error, which a few odd sites do
not pull. Each rule is then tested on sites it did not see: every country is left
out in turn, the rule is fitted on the others, and the error is taken at the sites
of the country left out. The script prints the gap by length of season, the fitted
rules, and the left-out error by region.

**Against published calendars.** Trial dates are not farmers' dates. The same gap is
worked out for the rain-fed planting day of the GGCMI phase 3 crop calendars
(Jagermeyr et al. 2021; maize, sorghum and millet, files as in
``compare_planting_with_onset.py``), in every cell with at least a hectare of the
crop in MapSPAM 2020 (``SPAM_PHYS_AREA.csv``, all technologies), weighted by that
area. The script prints the calendars' gap by length of season, fits the same line to
the calendars, and takes the error of each fitted rule on the other source: the
trials' rule on the calendars, and the calendars' rule on the trial sites. Writes
nothing.
"""

from __future__ import annotations

import itertools
import sys
import warnings
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import zarr
from compare_planting_with_onset import CROPS, ggcmi_planting, spam_area
from compare_season_starts import circular_gap
from numpy.typing import NDArray
from planting_dates_against_onset import read_events
from scipy import optimize

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage

Array = NDArray[np.float64]
Rule = Callable[[Array], Array]
BINS = (0, 60, 90, 120, 150, 180, 210, 366)
LONG_RAINS = 150
STARTS = np.arange(30.0, 151.0, 5.0)
CALENDAR_CROPS = ("maize", "sorghum", "millet")
MIN_HA = 1.0


def events_of(run_file: Path, era: Path) -> pd.DataFrame:
    """Return a run's planting events with their gap and the length of their season."""
    cfg = load_run(run_file)
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        raise SystemExit(f"run the onset stage first: {directory} is not complete")
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    years = np.asarray(store.array_of(group, "year")[:], dtype=np.int64)
    res = cfg.resolution_deg
    box = (lons[0] - res / 2, lats[-1] - res / 2, lons[-1] + res / 2, lats[0] + res / 2)
    print(f"run {cfg.name}:")
    events = read_events(era, box)
    row = np.floor((lats[0] + res / 2 - events.Latitude.to_numpy()) / res).astype(int)
    col = np.floor((events.Longitude.to_numpy() - (lons[0] - res / 2)) / res).astype(int)
    row, col = np.clip(row, 0, lats.size - 1), np.clip(col, 0, lons.size - 1)
    cells = sorted(set(zip(row.tolist(), col.tolist(), strict=True)))
    onset_at = np.full((years.size, 2, len(cells)), np.nan)
    end_at = np.full((years.size, 2, len(cells)), np.nan)
    onset, cessation = store.array_of(group, "onset"), store.array_of(group, "cessation")
    for k, (r, c) in enumerate(cells):
        onset_at[:, :, k] = np.asarray(onset[:, :, r, c], dtype=np.float64)
        end_at[:, :, k] = np.asarray(cessation[:, :, r, c], dtype=np.float64)
    onset_at[onset_at == NO_DATE] = np.nan
    end_at[end_at == NO_DATE] = np.nan
    where = np.array([cells.index(pair) for pair in zip(row.tolist(), col.tolist(), strict=True)])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        usual = np.nanmedian(onset_at, axis=0)[:, where]  # (season, event)
        length = np.nanmedian(end_at - onset_at, axis=0)[:, where]
    planted = pd.to_datetime(events.planted)
    day = (planted.dt.day_of_year.to_numpy() - 1).astype(np.float64)
    gaps = circular_gap(day[None], usual % 365)
    season = np.where(np.isfinite(gaps), np.abs(gaps), np.inf).argmin(axis=0)
    pick = np.arange(day.size)
    events["gap"] = gaps[season, pick]
    events["length"] = length[season, pick]
    events["season"] = season + 1
    events["run"] = cfg.name
    in_years = (planted.dt.year >= years[0]) & (planted.dt.year <= years[-1])
    events = events[in_years.to_numpy() & np.isfinite(events.gap) & np.isfinite(events.length)]
    print(f"  events with a season and its length: {len(events):,}")
    return events


def calendar_cells(run_file: Path, ggcmi: Path, spam: Path) -> pd.DataFrame:
    """Return, per cell and crop, the GGCMI planting gap, the season length and the crop area."""
    cfg = load_run(run_file)
    group = zarr.open_group(output_dir(cfg, get_stage("onset")) / ONSET_STORE, mode="r")
    lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    onset = np.asarray(store.array_of(group, "onset")[:], dtype=np.float64)
    cessation = np.asarray(store.array_of(group, "cessation")[:], dtype=np.float64)
    onset[onset == NO_DATE] = np.nan
    cessation[cessation == NO_DATE] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        usual = np.nanmedian(onset, axis=0)
        length = np.nanmedian(cessation - onset, axis=0)
    parts = []
    for crop in CALENDAR_CROPS:
        code, column = CROPS[crop]
        day = ggcmi_planting(ggcmi / f"{code}_rf_ggcmi_crop_calendar_phase3_v1.01.nc4", lats, lons)
        area = spam_area(spam, column, lats, lons)
        gaps = circular_gap(day[None], usual % 365)
        pick = np.where(np.isfinite(gaps), np.abs(gaps), np.inf).argmin(axis=0)[None]
        gap = np.take_along_axis(gaps, pick, axis=0)[0]
        season = np.take_along_axis(length, pick, axis=0)[0]
        ok = np.isfinite(gap) & np.isfinite(season) & (area >= MIN_HA)
        parts.append(
            pd.DataFrame(
                {
                    "run": cfg.name,
                    "crop": crop,
                    "gap": gap[ok],
                    "length": season[ok],
                    "ha": area[ok],
                }
            )
        )
    return pd.concat(parts, ignore_index=True)


def weighted_median(values: Array, weights: Array) -> float:
    order = np.argsort(values)
    total = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(total, total[-1] / 2)])


def fit_line(length: Array, gap: Array, weights: Array | None = None) -> tuple[float, float]:
    """Fit ``max(0, a + b * length)`` by least absolute error."""
    start = np.array([float(np.median(gap)) - 0.3 * float(np.median(length)), 0.3])
    w = np.ones_like(gap) if weights is None else weights
    found = optimize.minimize(
        lambda p: (w * np.abs(np.maximum(0.0, p[0] + p[1] * length) - gap)).sum(),
        start,
        method="Nelder-Mead",
        options={"xatol": 0.01, "fatol": 0.01, "maxiter": 4000},
    )
    return float(found.x[0]), float(found.x[1])


def fit_hinge(length: Array, gap: Array) -> tuple[float, float]:
    """Fit ``b * max(0, length - start)`` by least absolute error, over a grid of starts."""
    best = (np.inf, 0.0, 0.0)
    for start in STARTS:
        over = np.maximum(0.0, length - start)
        found = optimize.minimize_scalar(
            lambda b, over=over: np.abs(b * over - gap).sum(), bounds=(0.0, 2.0), method="bounded"
        )
        if found.fun < best[0]:
            best = (float(found.fun), float(start), float(found.x))
    return best[1], best[2]


def fitted(name: str, length: Array, gap: Array) -> tuple[Rule, str]:
    """Fit a rule and return it with its wording."""
    if name == "none":
        return (lambda x: np.zeros_like(x)), "delay = 0"
    if name == "constant":
        value = float(np.median(gap))
        return (lambda x: np.full_like(x, value)), f"delay = {value:.0f}"
    if name == "line":
        a, b = fit_line(length, gap)
        return (lambda x: np.maximum(0.0, a + b * x)), f"delay = max(0, {a:.1f} + {b:.3f} x length)"
    start, slope = fit_hinge(length, gap)
    return (
        (lambda x: slope * np.maximum(0.0, x - start)),
        f"delay = {slope:.3f} x max(0, length - {start:.0f})",
    )


def error_line(label: str, error: Array) -> str:
    size = np.abs(error)
    return (
        f"    {label:<28} {error.size:>4} sites: median error {np.median(error):>+4.0f}, "
        f"size {np.median(size):>3.0f}, within 15 days {(size <= 15).mean():>4.0%}, "
        f"within 30 days {(size <= 30).mean():>4.0%}"
    )


def against_calendars(cells: pd.DataFrame, sites: pd.DataFrame, trial_rule: Rule) -> None:
    """Print the calendars' gap by season length, and each source's rule on the other."""
    print(
        "GGCMI planting less the usual onset, by length of the rainy season (median by crop area):"
    )
    for (run, crop), part in cells.groupby(["run", "crop"]):
        if part.ha.sum() < 100_000:
            continue
        line = []
        for low, high in itertools.pairwise(BINS):
            band = part[(part.length >= low) & (part.length < high)]
            if band.ha.sum() >= 20_000:
                gap = weighted_median(band.gap.to_numpy(), band.ha.to_numpy())
                line.append(f"{low} to {high}: {gap:+.0f}")
        print(f"  {run}, {crop} ({part.ha.sum() / 1e6:.1f} Mha): " + "; ".join(line))
    length, gap, ha = cells.length.to_numpy(), cells.gap.to_numpy(), cells.ha.to_numpy()
    a, b = fit_line(length, gap, ha)
    print(f"line fitted to the calendars: delay = max(0, {a:.1f} + {b:.3f} x length)")
    print(
        "  error of each rule on the calendars (median by crop area; share of area within 30 days):"
    )
    for label, rule in (
        ("no delay", lambda x: np.zeros_like(x)),
        ("the trials' hinge", trial_rule),
        ("the calendars' line", lambda x: np.maximum(0.0, a + b * x)),
    ):
        for name, chosen in (
            ("Kenya run", cells.run == "kenya"),
            (
                f"other runs, rains under {LONG_RAINS}",
                (cells.run != "kenya") & (cells.length < LONG_RAINS),
            ),
            (
                f"other runs, rains of {LONG_RAINS} or more",
                (cells.run != "kenya") & (cells.length >= LONG_RAINS),
            ),
        ):
            part = chosen.to_numpy()
            error = gap[part] - rule(length[part])
            within = ha[part][np.abs(error) <= 30].sum() / ha[part].sum()
            print(
                f"    {label:<20} {name:<32} "
                f"{weighted_median(error, ha[part]):>+4.0f}, {within:>4.0%}"
            )
    print("  error of the calendars' line at the trial sites (gap less the delay):")
    site_length, site_gap = sites.length.to_numpy(), sites.gap.to_numpy()
    error = site_gap - np.maximum(0.0, a + b * site_length)
    for name, chosen in (
        ("all", np.ones(len(sites), dtype=bool)),
        ("Kenya run", (sites.run == "kenya").to_numpy()),
        (
            f"Sahel run, rains under {LONG_RAINS}",
            ((sites.run != "kenya") & (sites.length < LONG_RAINS)).to_numpy(),
        ),
        (f"rains of {LONG_RAINS} days or more", (sites.length >= LONG_RAINS).to_numpy()),
    ):
        print(error_line(name, error[chosen]))


def main(era: Path, ggcmi: Path, spam: Path, run_files: list[Path]) -> None:
    events = pd.concat([events_of(run_file, era) for run_file in run_files], ignore_index=True)
    key = ["run", "Country", "Site.ID", "Latitude", "Longitude", "season"]
    sites = events.groupby(key, dropna=False, as_index=False).agg(
        gap=("gap", "median"), length=("length", "first"), events=("gap", "size")
    )
    print(
        f"{len(events):,} events at {len(sites):,} sites and seasons, "
        f"in {sites.Country.nunique()} countries"
    )
    length, gap = sites.length.to_numpy(), sites.gap.to_numpy()
    print("gap by the usual length of the rainy season (sites):")
    for low, high in itertools.pairwise(BINS):
        band = (length >= low) & (length < high)
        if band.sum() >= 5:
            q1, mid, q3 = np.percentile(gap[band], [25, 50, 75])
            print(
                f"  {low:>3} to {high:>3} days: {int(band.sum()):>4} sites, "
                f"median gap {mid:+.0f} (middle half {q1:+.0f} to {q3:+.0f})"
            )
    regions = {
        "all": np.ones(len(sites), dtype=bool),
        "Kenya run": (sites.run == "kenya").to_numpy(),
        f"Sahel run, rains under {LONG_RAINS}": (
            (sites.run != "kenya") & (sites.length < LONG_RAINS)
        ).to_numpy(),
        f"rains of {LONG_RAINS} days or more": (sites.length >= LONG_RAINS).to_numpy(),
    }
    countries = sites.Country.fillna("unknown").to_numpy()
    for name in ("none", "constant", "line", "hinge"):
        _, wording = fitted(name, length, gap)
        print(f"{name}: fitted on all sites, {wording}")
        held_out = np.full(len(sites), np.nan)
        for country in np.unique(countries):
            out = countries == country
            if (~out).sum() < 10:
                continue
            rule, _ = fitted(name, length[~out], gap[~out])
            held_out[out] = gap[out] - rule(length[out])
        print("  error at sites of the country left out (gap less the delay):")
        for label, region in regions.items():
            chosen = region & np.isfinite(held_out)
            if chosen.sum() >= 5:
                print(error_line(label, held_out[chosen]))
    kenya_long = ((sites.run == "kenya") & (sites.length >= LONG_RAINS)).to_numpy()
    rule, _ = fitted("hinge", length, gap)
    if kenya_long.sum() >= 5:
        rest = gap[kenya_long] - rule(length[kenya_long])
        print(
            f"Kenya run, rains of {LONG_RAINS} days or more: {int(kenya_long.sum())} sites, "
            f"median gap {np.median(gap[kenya_long]):+.0f}; after the hinge fitted on all "
            f"sites {np.median(rest):+.0f}"
        )
    maize = events["Product.Simple"] == "Maize"
    rest = events.gap.to_numpy() - rule(events.length.to_numpy())
    print("what the hinge leaves, by crop (events; fitted on all sites):")
    for label, chosen in (
        ("maize", maize),
        ("other cereals", (events["Product.Subtype"] == "Cereals") & ~maize),
        ("legumes", events["Product.Subtype"] == "Legumes"),
    ):
        part = rest[chosen.to_numpy()]
        if part.size >= 10:
            print(
                f"  {label}: {part.size} events, median {np.median(part):+.0f}, "
                f"size {np.median(np.abs(part)):.0f}"
            )
    cells = pd.concat([calendar_cells(f, ggcmi, spam) for f in run_files], ignore_index=True)
    against_calendars(cells, sites, rule)


if __name__ == "__main__":
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    main(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        Path(sys.argv[3]),
        [Path(value) for value in sys.argv[4:]],
    )
