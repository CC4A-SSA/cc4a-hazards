"""Stage ``perennials``: drought windows, records per harvest and percentile tiers for perennials.

Decision 0030, building decision 0014 (perennial windows) for CC4A evidence decision
0017 (perennial loss tiers). For each perennial crop, harvest (1 or 2), year and cell
the store ``perennials.zarr`` holds:

- ``window_first``, ``window_end``: the drought window, days after 1 January of the
  season year, end excluded. Windows follow each year's own onset and cessation
  (decision 0014); where a season has no onset in a year, or one more than 60 days from
  the cell's usual onset, or a season under 30 days, the cell's usual dates stand in and
  ``start_flag`` is 1;
- ``drought_rain``: rainfall over the window, in whole dekads by the midpoint rule of
  the ``seasons`` stage;
- ``drought_tier``: for arabica, robusta, cocoa and tea, how rare the window's rain is
  against the cell's own years: 1 moderate (at or below the 10th percentile), 2 severe
  (5th), 3 extreme (2nd), 0 none, 255 no value. The loss is not estimated;
- ``perennial_damage``: 1 where a cocoa or tea record is in the extreme tier;
- ``tier_lagged``: the slot for a lagged tier on harvest t + 1, all 0 while the
  carry-over share is 0;
- for sugarcane, ``crop_year_degree_days``: sine degree days above 30 degC from onset
  S1 over 365 days, and ``cane_heat_beyond_valid_range``: that sum against the range of
  validity of the cane heat loss function, from the evidence snapshot shipped with the
  package (decision 0022). The heat tier itself (moderate from the evidence table's
  ``hazard_loss`` band, decision 0017) is not set here.

Cell-level results: ``arabica_main`` (the season, 1 or 2, that carries arabica's main
crop) and ``arabica_rule`` (which branch of the rule set it).
"""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from zarr.types import ArrayV3

from cc4a_hazards import store, validity
from cc4a_hazards.config import CaneIrrigation, RunConfig, data_root
from cc4a_hazards.dekad_cube import NO_DEGREE_DAYS
from cc4a_hazards.dekad_cube import STORE as DEKAD_STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR
from cc4a_hazards.errors import CheckFailedError, MissingInputError
from cc4a_hazards.grid import Grid
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.season_calendar import STORE as CALENDAR_STORE
from cc4a_hazards.seasons import MIDPOINTS, window_dekads, window_sums

log = logging.getLogger(__name__)

STORE = "perennials.zarr"
ZONES = "data/perennial_zones.csv"
CROPS = ("arabica", "robusta", "cocoa", "tea", "banana", "plantain", "sugarcane")
TIERED = ("arabica", "robusta", "cocoa", "tea")
"""Crops with percentile drought tiers and no loss estimate (CC4A evidence decision 0017)."""
DAMAGED = ("cocoa", "tea")
DAMAGE_MEANINGS = {"cocoa": "trees at risk", "tea": "young tea at risk"}
PERCENTILES = (10.0, 5.0, 2.0)
"""Moderate, severe and extreme: at or below these percentiles of the cell's own years."""
NO_TIER, NO_VALUE = 0, 255
ARABICA_DAYS, ROBUSTA_DAYS, TEA_AFTER_ONSET, YEAR = 200, 240, 30, 365
DRY_MM, DRY_SHARE = 50.0, 0.4
"""A dry month has less than 50 mm, or less than 40 % of the cell's mean month."""
EXCEPTION_MONTHS, EXCEPTION_RATIO = 2, 1.3
TEA_WARM_C = 13.0
WEST_CENTRAL_BELOW_LON = 28.0
"""Robusta west of this longitude keeps one harvest, flagged ``perennial_default``."""
CANE_BASE_C = 30.0
MAX_ONSET_SHIFT = 60
"""A year's onset is used only within this many days of the cell's usual onset."""
MIN_SEASON_DAYS = 30
"""A year's cessation is used only where the season it ends lasts this long."""
ROW_BAND = 16
MONTH_OF_DEKAD = np.repeat(np.arange(12), 3)
(RULE_NONE, RULE_ONE_SEASON, RULE_LONGEST, RULE_DRIEST3, RULE_LARGER, RULE_ZONE) = range(6)
RULE_NAMES = (
    "none",
    "one_season",
    "longest_dry_spell",
    "driest_three_months",
    "larger_rains",
    "zone_table",
)
INT_FILL = np.iinfo(np.int32).min

Floats = NDArray[np.float64]


@dataclass(frozen=True)
class Zone:
    """A box of the shipped table where a crop's rule is set by hand."""

    name: str
    crop: str
    rule: str
    south: float
    north: float
    west: float
    east: float
    fallback_day: float | None = None


@cache
def load_zones() -> tuple[Zone, ...]:
    """Read the shipped table of zone boxes (``data/perennial_zones.csv``)."""
    text = resources.files("cc4a_hazards").joinpath(ZONES).read_text(encoding="utf-8")
    zones = []
    for row in csv.DictReader(text.splitlines()):
        if row["rule"] not in ("main_s1", "main_s2", "both"):
            raise ValueError(f"{row['zone']}: unknown rule {row['rule']}")
        fallback = float(row["fallback_day"]) if row.get("fallback_day") else None
        zones.append(
            Zone(
                row["zone"], row["crop"], row["rule"],
                float(row["south"]), float(row["north"]), float(row["west"]), float(row["east"]),
                fallback,
            )
        )  # fmt: skip
    return tuple(zones)


def in_zones(lats: Floats, lons: Floats, rule: str, crop: str = "arabica") -> NDArray[np.bool_]:
    """Where cells (centres) fall in a box of the table with this rule."""
    inside = np.zeros(lats.shape, dtype=bool)
    for z in load_zones():
        if z.crop == crop and z.rule == rule:
            inside |= (lats >= z.south) & (lats <= z.north) & (lons >= z.west) & (lons <= z.east)
    return inside


def zone_fallback_day(lats: Floats, lons: Floats, crop: str = "arabica") -> Floats:
    """Return the table's fixed day of the main onset in its ``main_s2`` boxes, else ``nan``."""
    day = np.full(lats.shape, np.nan)
    for z in load_zones():
        if z.crop == crop and z.rule == "main_s2" and z.fallback_day is not None:
            inside = (lats >= z.south) & (lats <= z.north) & (lons >= z.west) & (lons <= z.east)
            day = np.where(inside, z.fallback_day, day)
    return day


def dry_months(monthly: Floats) -> NDArray[np.bool_]:
    """Dry months of a climatology ``(12, cells)``: under 50 mm or 40 % of the mean month."""
    mean = monthly.mean(axis=0, keepdims=True)
    return (monthly < DRY_MM) | (monthly < DRY_SHARE * mean)


def spell_before(dry: NDArray[np.bool_], month: NDArray[np.int64]) -> NDArray[np.int64]:
    """Length in months of the run of dry months that ends just before ``month``, per cell."""
    cells = dry.shape[1]
    length = np.zeros(cells, dtype=np.int64)
    going = np.ones(cells, dtype=bool)
    column = np.arange(cells)
    for back in range(1, 13):
        m = (month - back) % 12
        going &= dry[m, column]
        length += going
    return length


def rains_after(monthly: Floats, month: NDArray[np.int64]) -> Floats:
    """Rain of the three months from ``month``, per cell."""
    column = np.arange(monthly.shape[1])
    total = np.zeros(monthly.shape[1])
    for k in range(3):
        total += monthly[(month + k) % 12, column]
    return total


def arabica_main(
    monthly: Floats,
    onset_month: NDArray[np.int64],
    has: NDArray[np.bool_],
    lats: Floats,
    lons: Floats,
) -> tuple[NDArray[np.int64], NDArray[np.bool_], NDArray[np.uint8]]:
    """Return arabica's main season (0 or 1), whether both flowerings count, and the rule.

    Parameters
    ----------
    monthly
        Mean monthly rain, ``(12, cells)``.
    onset_month
        Month (0 to 11) of each season's usual onset, ``(2, cells)``.
    has
        Where each season exists, ``(2, cells)``.
    lats, lons
        Cell centres, for the zone table.
    """
    cells = monthly.shape[1]
    main = np.where(has[0], 0, 1).astype(np.int64)
    rule = np.where(has.any(axis=0), RULE_ONE_SEASON, RULE_NONE).astype(np.uint8)
    both = np.zeros(cells, dtype=bool)
    two = has.all(axis=0)
    dry = dry_months(monthly)
    spells = np.stack([spell_before(dry, onset_month[s]) for s in range(2)])
    longest = np.where(spells[1] > spells[0], 1, 0)
    # No dry month at all: the season after the driest three months.
    none_dry = ~dry.any(axis=0)
    three = np.zeros_like(monthly)  # three-month totals from each month
    for k in range(3):
        three += np.roll(monthly, -k, axis=0)
    driest_start = three.argmin(axis=0)
    after_driest = (driest_start + 3) % 12
    gap = np.stack([(onset_month[s] - after_driest) % 12 for s in range(2)])
    driest = np.where(gap[1] < gap[0], 1, 0)
    default = np.where(none_dry, driest, longest)
    main = np.where(two, default, main)
    rule = np.where(two, np.where(none_dry, RULE_DRIEST3, RULE_LONGEST), rule).astype(np.uint8)
    # The larger-rains exception: the other spell is also long enough and its rains larger.
    other = 1 - default
    column = np.arange(cells)
    other_spell = spells[other, column]
    larger = rains_after(monthly, onset_month[other, column]) >= EXCEPTION_RATIO * rains_after(
        monthly, onset_month[default, column]
    )
    exception = two & ~none_dry & (other_spell >= EXCEPTION_MONTHS) & larger
    main = np.where(exception, other, main)
    both |= exception
    rule = np.where(exception, RULE_LARGER, rule).astype(np.uint8)
    # The zone table overrides the rule (decision 0014). A main_s2 box where only one
    # season is found keeps that season here; the stage then uses the table's fixed day.
    to_s1 = two & in_zones(lats, lons, "main_s1")
    to_s2 = two & in_zones(lats, lons, "main_s2")
    main = np.where(to_s1, 0, np.where(to_s2, 1, main))
    rule = np.where(to_s1 | to_s2, RULE_ZONE, rule).astype(np.uint8)
    both |= two & in_zones(lats, lons, "both")
    return main, both & two, rule


def warm_again(tmean: Floats) -> Floats:
    """Return the day the dekadal mean temperature rises back above 13 degC.

    The search starts at the coldest dekad. ``nan`` where the mean never falls to 13 degC.
    ``tmean`` is ``(36, cells)``.
    """
    cells = tmean.shape[1]
    out = np.full(cells, np.nan)
    coldest = tmean.argmin(axis=0)
    cool = (tmean <= TEA_WARM_C).any(axis=0)
    for k in range(1, DEKADS_PER_YEAR + 1):
        d = (coldest + k) % DEKADS_PER_YEAR
        warm = tmean[d, np.arange(cells)] > TEA_WARM_C
        new = cool & np.isnan(out) & warm
        out = np.where(new, MIDPOINTS[d] - 5, out)
    return out


def percentile_tiers(values: Floats) -> NDArray[np.uint8]:
    """Tier each year of ``(years, cells)`` against the cell's own years (decision 0030).

    1 at or below the 10th percentile, 2 at or below the 5th, 3 at or below the 2nd, 0
    above; ``NO_VALUE`` for a year without a value, or a cell with fewer than three years.
    """
    held = np.isfinite(values)
    enough = held.sum(axis=0) >= 3
    tiers = np.full(values.shape, NO_VALUE, dtype=np.uint8)
    if not enough.any():
        return tiers
    part = values[:, enough]
    tier = np.zeros(part.shape, dtype=np.uint8)
    for level, p in enumerate(PERCENTILES, start=1):
        edge = np.nanpercentile(part, p, axis=0)
        tier = np.where(part <= edge[None], level, tier).astype(np.uint8)
    tiers[:, enough] = np.where(np.isfinite(part), tier, NO_VALUE)
    return tiers


def _days(values: NDArray[np.integer]) -> Floats:
    return np.where(values == NO_DATE, np.nan, values).astype(np.float64)


def _variables(
    group: zarr.Group, years: int, cane_valid: validity.ValidRange | None
) -> dict[str, ArrayV3]:
    dims = ("crop", "harvest", "year", "lat", "lon")
    chunks = (1, 1, years, 128, 128)
    out = {}
    spec = {
        "window_first": ("int16", NO_DATE, "First day of the drought window, days after 1 January"),
        "window_end": ("int16", NO_DATE, "Day after the last of the drought window"),
        "drought_rain": ("int32", INT_FILL, "Rainfall over the drought window"),
        "drought_tier": ("uint8", NO_VALUE, "Drought tier: 0 none, 1 to 3 moderate to extreme"),
        "start_flag": ("uint8", NO_VALUE, "1 where the usual date stood in: no onset that year"),
        "perennial_damage": ("uint8", NO_VALUE, "1 where the record is in the extreme tier"),
        "tier_lagged": ("uint8", NO_VALUE, "Lagged tier on harvest t + 1; 0 while no carry-over"),
    }  # fmt: skip
    for name, (dtype, fill, text) in spec.items():
        attrs: dict[str, str | int | float | list[float]] = {"long_name": text}
        if name == "drought_rain":
            attrs |= {"units": "mm", "scale_factor": 0.1, "add_offset": 0.0}
        if name == "drought_tier":
            attrs |= {
                "comment": "Loss not estimated (CC4A evidence decision 0017); edges at or below "
                "the 10th, 5th and 2nd percentile of the cell's own years. 255: no value",
            }
        if name == "perennial_damage":
            attrs |= {"comment": "; ".join(f"{c}: {m}" for c, m in DAMAGE_MEANINGS.items())}
        if name == "tier_lagged":
            attrs |= {"carry_over_share": 0.0}
        out[name] = store.add_variable(group, name, dims, dtype, chunks, fill, attrs)
    out["crop_year_degree_days"] = store.add_variable(
        group,
        "crop_year_degree_days",
        ("year", "lat", "lon"),
        "int32",
        (years, 128, 128),
        INT_FILL,
        {
            "long_name": "Sugarcane: sine degree days above 30 degC from onset S1 over 365 days",
            "units": "degC day",
            "scale_factor": 0.01,
            "add_offset": 0.0,
        },
    )
    out["cane_heat_beyond_valid_range"] = store.add_variable(
        group,
        "cane_heat_beyond_valid_range",
        ("year", "lat", "lon"),
        "int8",
        (years, 128, 128),
        None,
        validity.flag_attrs(cane_valid)
        | {
            "long_name": "Sugarcane: crop-year degree days against the heat loss function's "
            "range of validity"
        },
    )
    out["cane_irrigated_share"] = store.add_variable(
        group,
        "cane_irrigated_share",
        ("lat", "lon"),
        "uint8",
        (256, 256),
        NO_VALUE,
        {
            "long_name": "Sugarcane: irrigated over all physical area, MapSPAM 2020",
            "units": "1",
            "scale_factor": 0.01,
            "add_offset": 0.0,
            "comment": "255 where MapSPAM has no cane or the run sets no cane_irrigation",
        },
    )
    for name, text in (
        ("arabica_main", "Season carrying arabica's main crop: 1 or 2; 0 no season"),
        (
            "arabica_rule",
            "Rule that set it: " + ", ".join(f"{i} {n}" for i, n in enumerate(RULE_NAMES)),
        ),
    ):
        out[name] = store.add_variable(
            group, name, ("lat", "lon"), "uint8", (256, 256), None, {"long_name": text}
        )
    return out


def load_cane_share(fix: CaneIrrigation, grid: Grid) -> Floats:
    """Return the irrigated share of sugarcane at each cell of the run's grid.

    Each 0.05 degree cell takes the share of the MapSPAM cell (5 arc-minutes) that holds
    its centre; NaN where MapSPAM has no cane or the cell is outside its grid.

    Raises
    ------
    MissingInputError
        If the file is not under ``inputs/`` in the data root.
    CheckFailedError
        If its checksum differs from the settings.
    """
    path = data_root() / "inputs" / fix.share
    if not path.is_file():
        raise MissingInputError(f"the cane irrigation input {path} is missing")
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != fix.share_sha256:
        raise CheckFailedError(
            f"{path} has SHA-256 {digest}, not {fix.share_sha256} as the settings say"
        )
    with np.load(io.BytesIO(blob)) as npz:
        share = np.asarray(npz["share"], dtype=np.float64)
        west, north, step = float(npz["west"]), float(npz["north"]), float(npz["step"])
    rows = np.floor((north - grid.lats()) / step).astype(np.int64)
    cols = np.floor((grid.lons() - west) / step).astype(np.int64)
    out = np.full(grid.shape, np.nan)
    r_ok = (rows >= 0) & (rows < share.shape[0])
    c_ok = (cols >= 0) & (cols < share.shape[1])
    out[np.ix_(r_ok, c_ok)] = share[np.ix_(rows[r_ok], cols[c_ok])]
    return out


def _scaled(values: Floats, scale: float) -> NDArray[np.int32]:
    return np.where(np.isfinite(values), np.rint(values / scale), INT_FILL).astype(np.int32)


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``perennials`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``calendar``, ``onset`` and ``dekads``.
    out
        Directory to fill.

    Raises
    ------
    CheckFailedError
        If the inputs are not on the run's grid, do not cover the same years, or the cube
        lacks degree days above 30 degC.
    """
    started = time.monotonic()
    calendar = zarr.open_group(inputs["calendar"] / CALENDAR_STORE, mode="r")
    onset = zarr.open_group(inputs["onset"] / ONSET_STORE, mode="r")
    cube = zarr.open_group(inputs["dekads"] / DEKAD_STORE, mode="r")
    grid = cfg.grid()
    if store.array_of(calendar, "onset").shape[1:] != grid.shape:
        raise CheckFailedError("the calendar is not on the run's grid")
    years = np.asarray(store.array_of(onset, "year")[:])
    steps = int(store.array_of(cube, "rain_sum").shape[0])
    cube_first = int(store.dates_of(cube)[0].astype("datetime64[Y]").astype(int)) + 1970
    year_starts = ((years - cube_first) * DEKADS_PER_YEAR).astype(np.int64)
    if steps % DEKADS_PER_YEAR or year_starts.min() < 0 or year_starts.max() >= steps:
        raise CheckFailedError("the dekadal cube does not cover the onset stage's years")
    bases = (
        [round(float(b), 1) for b in np.asarray(store.array_of(cube, "base")[:])]
        if "base" in cube
        else []
    )
    if CANE_BASE_C not in bases:
        raise CheckFailedError("the dekadal cube has no degree days above 30.0 degC")
    group = store.create(
        out / STORE,
        grid,
        None,
        {
            "title": f"Perennial drought windows, harvests and tiers, run {cfg.name}",
            "comment": "Decisions 0014 and 0030; CC4A evidence decision 0017. Windows follow "
            "each year's own onset and cessation. "
            + (
                f"Sugarcane drought is not applied where MapSPAM 2020's irrigated share is "
                f"{cfg.cane_irrigation.cut_off:g} or more (decision 0014)."
                if cfg.cane_irrigation
                else "The irrigated share of sugarcane is not applied (no cane_irrigation)."
            ),
        },
    )
    store.add_axis(group, "harvest", np.array([1, 2], dtype=np.int32), {"long_name": "Harvest"})
    store.add_axis(group, "year", years.astype(np.int32), {"long_name": "Season year"})
    store.add_axis(
        group,
        "crop",
        np.arange(len(CROPS), dtype=np.int32),
        {
            "long_name": "Crop",
            "flag_values": list(range(len(CROPS))),
            "flag_meanings": " ".join(CROPS),
        },
    )
    cane_valid = validity.range_for(validity.load_table(), "sugarcane", "heat")
    targets = _variables(group, years.size, cane_valid)
    cane_beyond = [0, 0]
    fix = cfg.cane_irrigation
    cane_share = load_cane_share(fix, grid) if fix else np.full(grid.shape, np.nan)
    cut_off = fix.cut_off if fix else np.inf
    irrigated_cells = 0
    rain = store.array_of(cube, "rain_sum")
    rain_fill = int(rain.fill_value)
    degree = store.array_of(cube, "degree_days")
    lats, lons = grid.lats(), grid.lons()
    n_years = years.size
    rules = np.zeros(len(RULE_NAMES), dtype=np.int64)
    both_cells = 0
    tiered = {c: [0, 0, 0] for c in TIERED}
    for top in range(0, grid.nrows, ROW_BAND):
        band = slice(top, min(top + ROW_BAND, grid.nrows))
        shape = (band.stop - band.start, grid.ncols)
        cells = shape[0] * shape[1]
        la = np.repeat(lats[band], grid.ncols)
        share = cane_share[band].ravel()
        targets["cane_irrigated_share"][band] = (
            np.where(np.isfinite(share), np.rint(share * 100), NO_VALUE)
            .astype(np.uint8)
            .reshape(shape)
        )
        irrigated = np.nan_to_num(share, nan=0.0) >= cut_off
        irrigated_cells += int(irrigated.sum())
        lo = np.tile(lons, shape[0])
        raw_rain = np.asarray(rain[:, band]).reshape(steps, cells)
        rain_held = raw_rain != rain_fill
        rain_mm = raw_rain / 10
        raw_dd = np.asarray(degree[:, bases.index(CANE_BASE_C), band]).reshape(steps, cells)
        dd, dd_held = raw_dd / 100, raw_dd != NO_DEGREE_DAYS
        # Climatologies for the arabica rule and the tea start.
        by_year = (steps // DEKADS_PER_YEAR, DEKADS_PER_YEAR, cells)
        dekadal = np.where(rain_held, rain_mm, 0).reshape(by_year).sum(axis=0) / by_year[0]
        monthly = np.stack([dekadal[np.equal(MONTH_OF_DEKAD, m)].sum(axis=0) for m in range(12)])
        tmax = np.asarray(store.array_of(cube, "tmax_sum")[:, band], dtype=np.float64).reshape(
            steps, cells
        )
        tmin = np.asarray(store.array_of(cube, "tmin_sum")[:, band], dtype=np.float64).reshape(
            steps, cells
        )
        nmax = np.asarray(
            store.array_of(cube, "tmax_valid_days")[:, band], dtype=np.float64
        ).reshape(steps, cells)
        nmin = np.asarray(
            store.array_of(cube, "tmin_valid_days")[:, band], dtype=np.float64
        ).reshape(steps, cells)
        with np.errstate(invalid="ignore", divide="ignore"):
            tmean = (
                np.where(nmax > 0, tmax, 0).reshape(by_year).sum(axis=0)
                / nmax.reshape(by_year).sum(axis=0)
                + np.where(nmin > 0, tmin, 0).reshape(by_year).sum(axis=0)
                / nmin.reshape(by_year).sum(axis=0)
            ) / 20
        usual_on = _days(np.asarray(store.array_of(calendar, "onset")[:, band])).reshape(2, cells)
        usual_off = _days(np.asarray(store.array_of(calendar, "cessation")[:, band])).reshape(
            2, cells
        )
        has = np.isfinite(usual_on)
        on = _days(np.asarray(store.array_of(onset, "onset")[:, :, band])).reshape(
            n_years, 2, cells
        )
        off = _days(np.asarray(store.array_of(onset, "cessation")[:, :, band])).reshape(
            n_years, 2, cells
        )
        # A year's onset far from the usual one, or a season of a few days, is taken as
        # no onset that year: the usual dates stand in and the record is marked.
        shift = (on - usual_on[None] + 182.5) % 365 - 182.5
        odd = np.isfinite(on) & (np.abs(shift) > MAX_ONSET_SHIFT)
        short = np.isfinite(off) & np.isfinite(on) & (off - on < MIN_SEASON_DAYS)
        missing = (~np.isfinite(on) | odd | short) & has[None]
        on = np.where(np.isfinite(on) & ~odd & ~short, on, usual_on[None])
        off = np.where(np.isfinite(off) & ~odd & ~short, off, usual_off[None])
        on_month = np.where(has, (np.nan_to_num(usual_on) % 365 // 30.42).astype(np.int64) % 12, 0)
        main, both, rule = arabica_main(monthly, on_month, has, la, lo)
        rule = np.where(has.any(axis=0), rule, RULE_NONE).astype(np.uint8)
        targets["arabica_main"][band] = (
            np.where(has.any(axis=0), main + 1, 0).reshape(shape).astype(np.uint8)
        )
        both_cells += int(both.sum())
        # The next year's S1 onset, relative to this year.
        next_on1 = np.full((n_years, cells), np.nan)
        next_on1[:-1] = on[1:, 0] + YEAR
        last_season = np.where(has[1], 1, 0)
        column = np.arange(cells)
        last_off = off[:, last_season, column] if n_years else off[:, 0]
        warm = warm_again(tmean)
        two = has.all(axis=0)
        west = lo < WEST_CENTRAL_BELOW_LON
        windows: dict[str, list[tuple[Floats, Floats, NDArray[np.bool_]]]] = {}
        on_main = on[:, main, column]
        # A main_s2 box of the zone table where only one season is found: the table's
        # fixed day stands in every year (decision 0030), marked as a usual date.
        fixed = np.where(two, np.nan, zone_fallback_day(la, lo))
        use_fixed = np.isfinite(fixed) & has.any(axis=0)
        on_main = np.where(use_fixed[None], fixed[None], on_main)
        rule = np.where(use_fixed, RULE_ZONE, rule).astype(np.uint8)
        targets["arabica_rule"][band] = rule.reshape(shape)
        rules += np.bincount(rule, minlength=len(RULE_NAMES))
        on_other = on[:, 1 - main, column]
        miss_main = missing[:, main, column] | use_fixed[None]
        miss_other = missing[:, 1 - main, column]
        windows["arabica"] = [
            (on_main, on_main + ARABICA_DAYS, miss_main),
            (np.where(both[None], on_other, np.nan), on_other + ARABICA_DAYS, miss_other),
        ]
        windows["robusta"] = [
            (on[:, 0], on[:, 0] + ROBUSTA_DAYS, missing[:, 0]),
            (
                np.where((two & ~west)[None], on[:, 1], np.nan),
                on[:, 1] + ROBUSTA_DAYS,
                missing[:, 1],
            ),
        ]
        windows["cocoa"] = [(last_off, next_on1, missing[:, 0])]
        tea_first = np.where(
            two[None], off[:, 1], np.where(np.isfinite(warm)[None], warm[None], off[:, 0])
        )
        windows["tea"] = [(tea_first, next_on1 + TEA_AFTER_ONSET, missing[:, 0])]
        windows["banana"] = [(on[:, 0], on[:, 0] + YEAR, missing[:, 0])]
        windows["plantain"] = windows["banana"]
        cane_end = np.where(two[None], on[:, 0] + YEAR, off[:, 0])
        windows["sugarcane"] = [(on[:, 0], cane_end, missing[:, 0])]
        for c, crop in enumerate(CROPS):
            for h, (first, end, miss) in enumerate(windows[crop]):
                first = np.where(np.isfinite(end), first, np.nan)
                ok = np.isfinite(first) & np.isfinite(end) & (end > first)
                if crop == "sugarcane":
                    ok &= ~irrigated[None]  # no drought on irrigated cane (decision 0014)
                first, end = np.where(ok, first, np.nan), np.where(ok, end, np.nan)
                lo_d, hi_d = window_dekads(first.ravel(), end.ravel())
                lo_d, hi_d = lo_d.reshape(n_years, cells), hi_d.reshape(n_years, cells)
                total = window_sums(rain_mm, rain_held, lo_d, hi_d, year_starts)
                put = (c, h, slice(None), band)
                targets["window_first"][put] = (
                    np.where(ok, first, NO_DATE).astype(np.int16).reshape(n_years, *shape)
                )
                targets["window_end"][put] = (
                    np.where(ok, end, NO_DATE).astype(np.int16).reshape(n_years, *shape)
                )
                targets["drought_rain"][put] = _scaled(total, 0.1).reshape(n_years, *shape)
                targets["start_flag"][put] = (
                    np.where(ok, miss, NO_VALUE).astype(np.uint8).reshape(n_years, *shape)
                )
                if crop in TIERED:
                    tiers = percentile_tiers(total)
                    targets["drought_tier"][put] = tiers.reshape(n_years, *shape)
                    for k in range(3):
                        tiered[crop][k] += int((tiers == k + 1).sum())
                    lagged = np.where(tiers == NO_VALUE, NO_VALUE, NO_TIER).astype(np.uint8)
                    targets["tier_lagged"][put] = lagged.reshape(n_years, *shape)
                    if crop in DAMAGED:
                        damage = np.where(tiers == NO_VALUE, NO_VALUE, tiers == 3).astype(np.uint8)
                        targets["perennial_damage"][put] = damage.reshape(n_years, *shape)
                if crop == "sugarcane" and h == 0:
                    year_end = np.where(np.isfinite(on[:, 0]), on[:, 0] + YEAR, np.nan)
                    lo_c, hi_c = window_dekads(on[:, 0].ravel(), year_end.ravel())
                    heat = window_sums(
                        dd,
                        dd_held,
                        lo_c.reshape(n_years, cells),
                        hi_c.reshape(n_years, cells),
                        year_starts,
                    )
                    targets["crop_year_degree_days"][:, band] = _scaled(heat, 0.01).reshape(
                        n_years, *shape
                    )
                    beyond = validity.flag(heat, np.isfinite(heat), cane_valid)
                    targets["cane_heat_beyond_valid_range"][:, band] = beyond.reshape(
                        n_years, *shape
                    )
                    cane_beyond[0] += int(np.isin(beyond, (validity.ABOVE, validity.BELOW)).sum())
                    cane_beyond[1] += int((beyond >= 0).sum())
        log.info("perennials: rows %d to %d done", band.start, band.stop)
    store.finish(out / STORE)
    source = validity.snapshot_source()
    return {
        "crops": list(CROPS),
        "years": [int(years[0]), int(years[-1])],
        "arabica_rule_cells": {n: int(rules[i]) for i, n in enumerate(RULE_NAMES) if rules[i]},
        "arabica_cells_with_both_flowerings": both_cells,
        "tier_records_moderate_severe_extreme": {c: list(v) for c, v in tiered.items()},
        "irrigated_share": (
            {
                "source": fix.share,
                "cut_off": fix.cut_off,
                "cane_cells_without_drought": irrigated_cells,
            }
            if fix
            else "not applied: the run sets no cane_irrigation"
        ),
        "cane_heat_beyond_valid_range": {
            "crop_years_beyond": cane_beyond[0],
            "crop_years_judged": cane_beyond[1],
            "valid_metric_max": None if cane_valid is None else cane_valid.high,
        },
        "evidence_commit": source.get("commit", ""),
        "evidence_snapshot_sha256": source.get("snapshot_sha256", ""),
        "seconds": round(time.monotonic() - started, 1),
    }
