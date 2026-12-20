"""Stage ``calendar``: where each crop's season sits in each cell, and how long it is.

The output is ``calendar.zarr``. It has no year axis: a window has the same
dates every year in a cell (decision 0016). For each cell and season it holds
the usual onset and cessation of the rains and the day of sowing, and for each
crop the length of the cycle, where the heat window falls inside it, and the
weight of the season.

The usual onset is the median of the years' onsets from the ``onset`` stage.
Sowing is on the usual onset, except in West African cells with one rainy
season, where it is 15 days later (decision 0020). Cycles are counted from sowing.
The length of a cycle follows decision 0013, as far as its inputs exist today:

- **thermal time** for a crop with a thermal time in the methods table (maize):
  the days it takes, from the usual onset, for the climatological degree days
  between the crop's base and its upper limit to reach that total. Where the
  table gives several maturity classes, a cell gets the longest class that
  matures by the usual end of the rains plus 45 days, and the shortest class
  where none does (decision 0018);
- **the photoperiod rule** for sorghum and pearl millet in the West African
  savanna: flowering 10 days before the usual end of the rains, maturity 32 days
  later, and at least 60 days from sowing to flowering;
- **fixed days** for the same two crops in the Sahel, cut short where they would
  mature more than 45 days after the usual end of the rains (decision 0021);
- **trial medians by zone** (the CC4A warmth bands, decision 0028) for the
  fixed-days crops the zone table covers (cowpea, groundnut, soybean, rice), where
  the run sets ``cycle_zones``: the
  median planting-to-harvest days of the cell's zone where it rests on at least 10
  season-sites from at least 3 datasets, else of the crop over sub-Saharan Africa,
  less the crop's harvest gap (decision 0028);
- **RiceAtlas** for rice, where the run sets ``rice_calendar`` (decision 0033): the
  RiceAtlas season of the unit holding the cell's centre whose day of going into the
  field (planting peak, plus the seedling age of transplanted rice) is nearest the
  cell's sowing, if within ``match_days``; its ``MATURITY`` less the seedling age and
  the harvest gap. Elsewhere rice keeps the trial medians;
- otherwise **the stage durations of Concern Worldwide (2017), summed**, and
  where the report gives none, **120 days**.

The country tables of trial medians, the second-season weights and the windows of
perennial crops are not built. Every length says which rule set
it (``cycle_source``), so a fallback can be told from a result.
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Literal, cast

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from zarr.types import ArrayV3

from cc4a_hazards import store
from cc4a_hazards.config import CycleZones, RiceCalendar, RunConfig, data_root
from cc4a_hazards.crops import heat_window, stage_windows
from cc4a_hazards.dekad_cube import NO_DEGREE_DAYS
from cc4a_hazards.dekad_cube import STORE as DEKAD_STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR, days_in_dekad
from cc4a_hazards.errors import CheckFailedError, MissingInputError
from cc4a_hazards.grid import Grid
from cc4a_hazards.onset import ANNUAL, NO_DATE, NO_SEASON
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.zones import warmth_bands

log = logging.getLogger(__name__)

STORE = "calendar.zarr"
TABLE = "data/crop_cycle_methods.csv"
DAYS = 365
ROW_BAND = 64
"""Rows worked on at a time, so memory use does not grow with the height of the box."""
MIN_YEARS = 10
"""A season has a usual onset where it began in at least this many years (or in
every year of a shorter run)."""
DEFAULT_DAYS = 120
FLOWER_BEFORE_END = 10
"""Photoperiod rule: flowering this many days before the usual end of the rains."""
FLOWER_TO_MATURITY = 32
"""Photoperiod rule: days from flowering to maturity (30 to 35)."""
MIN_TO_FLOWER = 60
"""Photoperiod rule: fewest days from sowing to flowering."""
SOWING_DELAY = 15
"""Days from the usual onset to sowing in West African cells with one rainy season
(decision 0020). No delay elsewhere."""
FIT_PAST_END = 45
"""Days after the usual end of the rains by which a crop must mature: a maturity class
fits a season if it matures by then (decision 0018), and the Sahel's fixed lengths are
cut short to it, never below ``MIN_TO_FLOWER`` days (decision 0021). A judgement
between the 20 days of FAO (1996) and the about 60 days by which ASAP's season
outlasts the rains."""
WEST_AFRICA = (-18.0, 25.0, 4.0, 20.0)
"""West, east, south and north limits, in degrees, of where the two rules above apply."""
SAHEL_BELOW_MM, SAVANNA_BELOW_MM = 600.0, 1100.0
"""Mean yearly rainfall under which a West African cell counts as Sahel, and as savanna."""

(
    NONE,
    THERMAL,
    PHOTOPERIOD,
    SAHEL_FIXED,
    CONCERN_SUM,
    CONCERN_MIN,
    DEFAULT,
    THERMAL_PAST,
    WET_SAVANNA_FIXED,
    TRIAL_ZONE,
    TRIAL_AFRICA,
    RICEATLAS,
) = range(12)
SOURCE_NAMES = (
    "none",
    "thermal_time",
    "photoperiod",
    "sahel_fixed",
    "concern_sum",
    "concern_min",
    "cycle_default",
    "thermal_time_past_rains",
    "wet_savanna_fixed",
    "trial_zone",
    "trial_africa",
    "riceatlas",
)
"""``thermal_time_past_rains``: the shortest maturity class, where even that one matures
more than ``FIT_PAST_END`` days after the usual end of the rains, or the end is unknown.
``wet_savanna_fixed``: a photoperiod crop in a West African cell with one rainy season
and ``SAVANNA_BELOW_MM`` or more, which keeps the Concern length; the step at that line
is a known limit (decision 0023). ``trial_zone``: the trial median of the cell's
zone, in the scheme the run's zone inputs name (CC4A warmth bands since calendar
version 7); ``trial_africa``: the crop's trial median over sub-Saharan Africa, where
the zone has too few trials (decision 0028). ``riceatlas``: the matched RiceAtlas season
of the cell's unit (decision 0033)."""
RICE = "rice"
"""The crop that takes its cycle from RiceAtlas where the run sets ``rice_calendar``."""

Floats = NDArray[np.float64]
Days = NDArray[np.int16]


@dataclass(frozen=True)
class CycleMethod:
    """How the cycle length of one crop is worked out (decision 0013).

    Attributes
    ----------
    crop
        Crop name, as in the crop temperature table.
    method
        The crop's group in decision 0013.
    base_c
        Base temperature of the thermal time. ``None`` where no thermal time
        has been chosen: the crop then falls back.
    upper_c
        Temperature above which a day adds no more degree days. ``None`` for no limit.
    classes, thermal_times
        Maturity classes from the shortest to the longest, and the degree days
        from sowing to maturity of each. One class named ``single`` where the
        table gives one total; empty where it gives none.
    sahel_days
        Cycle length in the Sahel, for the crops of the photoperiod group.
    harvest_gap_days
        Days from physiological maturity to harvest, taken off a trial's
        planting-to-harvest length (decision 0013, point 4), and off a RiceAtlas
        length (decision 0033).
    """

    crop: str
    method: Literal["thermal", "photoperiod", "fixed"]
    base_c: float | None
    upper_c: float | None
    classes: tuple[str, ...]
    thermal_times: tuple[float, ...]
    sahel_days: int | None
    harvest_gap_days: float = 0.0


def _table_bytes() -> bytes:
    return resources.files("cc4a_hazards").joinpath(TABLE).read_bytes()


@cache
def load_methods() -> tuple[CycleMethod, ...]:
    """Read the table of cycle-length methods shipped with the package.

    Raises
    ------
    ValueError
        If a row names an unknown method, gives half of a thermal time, or
        gives maturity classes that do not match its thermal times or are not
        in order of length.
    """
    rows = csv.DictReader(_table_bytes().decode("utf-8").splitlines())
    methods: list[CycleMethod] = []
    for row in rows:
        method = row["method"]
        if method not in ("thermal", "photoperiod", "fixed"):
            raise ValueError(f"{row['crop']}: unknown method '{method}'")
        base = float(row["base_c"]) if row["base_c"] else None
        upper = float(row["upper_c"]) if row["upper_c"] else None
        totals = tuple(float(v) for v in row["thermal_time_cd"].split(";") if v)
        names = tuple(v for v in row["classes"].split(";") if v) or ("single",) * len(totals)
        if (base is None) != (not totals):
            raise ValueError(f"{row['crop']}: a thermal time needs a base and a total")
        if len(names) != len(totals) or len(set(names)) != len(names):
            raise ValueError(f"{row['crop']}: one distinct class name for each thermal time")
        if any(b <= a for a, b in itertools.pairwise(totals)):
            raise ValueError(f"{row['crop']}: classes go from the shortest to the longest")
        if upper is not None and (base is None or upper <= base):
            raise ValueError(f"{row['crop']}: the upper limit must be above the base")
        sahel = int(row["sahel_days"]) if row["sahel_days"] else None
        methods.append(
            CycleMethod(
                row["crop"],
                cast(Literal["thermal", "photoperiod", "fixed"], method),
                base,
                upper,
                names,
                totals,
                sahel,
                float(row.get("harvest_gap_days") or 0.0),
            )
        )
    return tuple(methods)


@dataclass(frozen=True)
class ZoneMedians:
    """Trial medians of cycle length by zone, for one run (decision 0028).

    Attributes
    ----------
    codes
        The zone of every cell of the run's grid, 0 where the map has none; ``None``
        where the zones are the warmth bands, worked out band by band from the cube.
    medians
        For each crop, the median planting-to-harvest days by zone code (an array of
        256), ``nan`` where the zone fails the rule of 10 season-sites from 3 datasets.
    africa
        For each crop, the median over sub-Saharan Africa.
    """

    codes: NDArray[np.uint8] | None
    medians: dict[str, Floats]
    africa: dict[str, float]


def _input(name: str, sha256: str, what: str = "cycle-zone") -> bytes:
    path = data_root() / "inputs" / name
    if not path.is_file():
        raise MissingInputError(f"the {what} input {path} is missing")
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != sha256:
        raise CheckFailedError(f"{path} has SHA-256 {digest}, not {sha256} as the settings say")
    return blob


def load_cycle_zones(fix: CycleZones, grid: Grid) -> ZoneMedians:
    """Read the zone table and the zone grid, and cut the grid to the run's box.

    Raises
    ------
    MissingInputError
        If either file is not under ``inputs/`` in the data root.
    CheckFailedError
        If a checksum differs from the settings, or the zone grid does not cover the
        run's box on the same 0.05 degree lines.
    """
    medians: dict[str, Floats] = {}
    africa: dict[str, float] = {}
    for row in csv.DictReader(_input(fix.table, fix.table_sha256).decode("utf-8").splitlines()):
        crop, zone = row["crop"], int(row["zone"])
        lut = medians.setdefault(crop, np.full(256, np.nan))
        if zone == 0:
            africa[crop] = float(row["median_days"])
        elif row["passes"] == "1":
            lut[zone] = float(row["median_days"])
    missing = sorted(set(medians) - set(africa))
    if missing:
        raise CheckFailedError(f"the zone table has no sub-Saharan median for {missing}")
    if fix.grid is None or fix.grid_sha256 is None:
        return ZoneMedians(None, medians, africa)
    held = np.load(io.BytesIO(_input(fix.grid, fix.grid_sha256)))
    codes = np.asarray(held["codes"], dtype=np.uint8)
    cut = _cut(codes, float(held["west"]), float(held["north"]), float(held["res"]), grid, "zone")
    return ZoneMedians(cut, medians, africa)


def _cut[T: np.generic](
    values: NDArray[T], west: float, north: float, res: float, grid: Grid, what: str
) -> NDArray[T]:
    """Return the part of a grid of cells that covers the run's box.

    Raises
    ------
    CheckFailedError
        If the grid does not cover the run's box on the same grid lines.
    """
    col = (grid.west - west) / res
    row0 = (north - grid.north) / res
    if (
        abs(res - grid.res) > 1e-9
        or abs(col - round(col)) > 1e-6
        or abs(row0 - round(row0)) > 1e-6
        or round(col) < 0
        or round(row0) < 0
        or round(row0) + grid.nrows > values.shape[0]
        or round(col) + grid.ncols > values.shape[1]
    ):
        raise CheckFailedError(f"the {what} grid does not cover the run's box on its grid lines")
    r, c = round(row0), round(col)
    return values[r : r + grid.nrows, c : c + grid.ncols]


@dataclass(frozen=True)
class RiceUnits:
    """RiceAtlas units and their rice seasons, for one run (decision 0033).

    Attributes
    ----------
    unit
        The unit (RiceAtlas ``OBJECTID``) holding each cell's centre on the run's grid,
        0 for none.
    field_day
        Per unit (indexed by ``OBJECTID``) and RiceAtlas season (3), the day after
        1 January on which the crop goes into the field: the planting peak, plus the
        seedling age where it is above 0. ``nan`` where the unit has no such season.
    field_days
        The days from going into the field to harvest: ``MATURITY`` less the seedling
        age where it is above 0.
    no_seedling_age
        Whether RiceAtlas gives no seedling age for the season (-1).
    """

    unit: NDArray[np.uint16]
    field_day: Floats
    field_days: Floats
    no_seedling_age: NDArray[np.bool_]


def load_rice_units(fix: RiceCalendar, grid: Grid) -> RiceUnits:
    """Read the RiceAtlas units of ``scripts/riceatlas_units.py`` and cut them to the box.

    RiceAtlas gives days of the year counted from 1; they are turned into days after
    1 January. A season is absent where its ``MATURITY`` is 0.

    Raises
    ------
    MissingInputError
        If the file is not under ``inputs/`` in the data root.
    CheckFailedError
        If its checksum differs from the settings, or its grid does not cover the
        run's box on the same 0.05 degree lines.
    """
    held = np.load(io.BytesIO(_input(fix.units, fix.sha256, "RiceAtlas")))
    unit = np.asarray(held["unit"], dtype=np.uint16)
    west, north, step = float(held["west"]), float(held["north"]), float(held["step"])
    cut = _cut(unit, west, north, step, grid, "RiceAtlas")
    ids = np.asarray(held["objectid"], dtype=np.int64)
    size = int(max(ids.max(initial=0), unit.max(initial=0))) + 1
    planted = np.asarray(held["plant_pk"], dtype=np.float64)
    maturity = np.asarray(held["maturity"], dtype=np.float64)
    seedling = np.asarray(held["seed_age"], dtype=np.float64)
    present = maturity > 0
    nursery = np.maximum(seedling, 0)
    field_day = np.full((size, 3), np.nan)
    field_days = np.full((size, 3), np.nan)
    no_age = np.zeros((size, 3), dtype=bool)
    field_day[ids] = np.where(present, (planted - 1 + nursery) % DAYS, np.nan)
    field_days[ids] = np.where(present, maturity - nursery, np.nan)
    no_age[ids] = present & (seedling < 0)
    return RiceUnits(cut, field_day, field_days, no_age)


def riceatlas_days(
    rice: RiceUnits, units: NDArray[np.uint16], sown: Floats, match_days: int
) -> tuple[Floats, NDArray[np.bool_], NDArray[np.bool_]]:
    """Return the RiceAtlas length of the season nearest each cell's sowing.

    Parameters
    ----------
    rice
        The RiceAtlas units of the run.
    units
        The unit of each cell, 0 for none.
    sown
        The cell's usual day of sowing, ``nan`` where it has no such season.
    match_days
        Largest distance, round the year, from sowing to the day the RiceAtlas season
        goes into the field.

    Returns
    -------
    tuple
        Days from going into the field to harvest (``nan`` where no season matches),
        whether a season matches, and whether the matched season has no seedling age.
    """
    day = rice.field_day[units]
    with np.errstate(invalid="ignore"):
        apart = np.abs((day - sown[..., None] + DAYS / 2) % DAYS - DAYS / 2)
    apart = np.where(np.isfinite(apart), apart, np.inf)
    nearest = apart.argmin(axis=-1)[..., None]
    matched = np.take_along_axis(apart, nearest, axis=-1)[..., 0] <= match_days
    days = np.take_along_axis(rice.field_days[units], nearest, axis=-1)[..., 0]
    unknown = np.take_along_axis(rice.no_seedling_age[units], nearest, axis=-1)[..., 0]
    return np.where(matched, days, np.nan), matched, matched & unknown


def usual_dates(
    onset: NDArray[np.int16], cessation: NDArray[np.int16], min_years: int
) -> tuple[Floats, Floats, NDArray[np.uint8]]:
    """Return the usual onset and cessation of a season: the medians over the years.

    Parameters
    ----------
    onset, cessation
        Days after 1 January of each season year, ``(year, ...)``, ``NO_DATE``
        where the season has no onset that year.
    min_years
        Fewest years with an onset for a season to have usual dates.

    Returns
    -------
    tuple
        The usual onset and cessation (``nan`` where the season began in too
        few years), and the number of years with an onset.
    """
    found = onset != NO_DATE
    years = found.sum(axis=0)
    enough = years >= min_years
    first = _median(onset, found)
    last = _median(cessation, found & (cessation != NO_DATE))
    return (
        np.where(enough, np.rint(first), np.nan),
        np.where(enough, np.rint(last), np.nan),
        years.astype(np.uint8),
    )


def _median(values: NDArray[np.int16], held: NDArray[np.bool_]) -> Floats:
    """Return the median along the first axis of the values that are held; ``nan`` for none."""
    ordered = np.sort(np.where(held, values, np.nan), axis=0)  # missing values sort last
    count = held.sum(axis=0)
    low = np.maximum((count - 1) // 2, 0)[None]
    high = (count // 2)[None]
    high = np.minimum(high, ordered.shape[0] - 1)
    middle = np.take_along_axis(ordered, low, axis=0) + np.take_along_axis(ordered, high, axis=0)
    out: Floats = np.where(count > 0, middle[0] / 2, np.nan)
    return out


def daily_rate(dekad_sum: Floats, dekad_days: Floats) -> NDArray[np.float32]:
    """Spread climatological dekad totals over the days of a 365-day year.

    Parameters
    ----------
    dekad_sum
        A quantity summed over each of the 36 dekads and over the years,
        ``(36, ...)``.
    dekad_days
        The days that went into each sum, the same shape.

    Returns
    -------
    numpy.ndarray
        The mean per day, ``(365, ...)``: every day of a dekad holds the dekad's mean.
    """
    with np.errstate(invalid="ignore", divide="ignore"):
        per_day = np.where(dekad_days > 0, dekad_sum / dekad_days, np.nan)
    lengths = [days_in_dekad(2021, dekad) for dekad in range(1, DEKADS_PER_YEAR + 1)]
    return np.repeat(per_day, lengths, axis=0).astype(np.float32)


def thermal_days(rate: NDArray[np.float32], start: Floats, total: float) -> Days:
    """Return the days from a start day until degree days add up to a total.

    Parameters
    ----------
    rate
        Climatological degree days per day, ``(365, cell)``.
    start
        Day after 1 January on which the count starts, per cell; ``nan`` for none.
        A start outside 0 to 364 is taken round the year.
    total
        The degree days to reach.

    Returns
    -------
    numpy.ndarray
        Days, counting the start day, per cell. ``NO_DATE`` where there is no
        start or the total is not reached within a year.
    """
    cells = np.arange(rate.shape[1])
    has_start = np.isfinite(start)
    first = np.where(has_start, start, 0).astype(np.int64) % DAYS
    run = np.cumsum(np.concatenate([rate, rate]), axis=0, dtype=np.float64)
    before = np.where(first > 0, run[first - 1, cells], 0.0)
    position = np.arange(2 * DAYS)[:, None]
    reached = (run - before >= total) & (position >= first) & (position < first + DAYS)
    hit = reached.argmax(axis=0)
    ok = has_start & reached.any(axis=0)
    return np.where(ok, hit - first + 1, NO_DATE).astype(np.int16)


def pick_class(
    lengths: Floats, room: Floats
) -> tuple[Floats, NDArray[np.uint8], NDArray[np.bool_]]:
    """Choose, per cell, the longest maturity class that fits the rainy season.

    Parameters
    ----------
    lengths
        Cycle length of each class, ``(class, ...)``, from the shortest class to
        the longest; ``nan`` where a class does not mature within a year.
    room
        Days from sowing to the latest acceptable maturity, per cell; ``nan``
        where the end of the rains is unknown.

    Returns
    -------
    tuple
        The chosen length (``nan`` where no class matures), the number of the
        chosen class counted from 1 (0 for none), and whether it fits. Where no
        class fits, or the room is unknown, the shortest class is chosen and
        marked as not fitting.
    """
    chosen: Floats = lengths[0].copy()
    number = np.where(np.isfinite(chosen), 1, 0).astype(np.uint8)
    with np.errstate(invalid="ignore"):
        fits = np.isfinite(chosen) & (chosen <= room)
        for k in range(1, lengths.shape[0]):
            better = np.isfinite(lengths[k]) & (lengths[k] <= room)
            chosen = np.where(better, lengths[k], chosen)
            number = np.where(better, k + 1, number).astype(np.uint8)
            fits = fits | better
    return chosen, number, fits


def photoperiod_days(onset: Floats, cessation: Floats) -> Floats:
    """Return the cycle length under the photoperiod rule (decision 0013).

    Flowering falls ``FLOWER_BEFORE_END`` days before the usual end of the
    rains, but no sooner than ``MIN_TO_FLOWER`` days after sowing; maturity is
    ``FLOWER_TO_MATURITY`` days later. A later sowing gives a shorter cycle.
    """
    flowering = np.maximum(cessation - FLOWER_BEFORE_END, onset + MIN_TO_FLOWER)
    out: Floats = flowering + FLOWER_TO_MATURITY - onset
    return out


def concern_days(crop: str) -> tuple[int | None, int]:
    """Return the cycle length the Concern (2017) stage durations add up to.

    Returns
    -------
    tuple
        The days and the ``cycle_source`` code: the midpoint of the shortest
        and longest totals; the shortest where the report gives no upper
        limit; ``None`` and the default code where it gives no durations.
    """
    windows = stage_windows(crop)
    if windows is None:
        return None, DEFAULT
    last = windows[-1]
    if last.end_max is None:
        return last.end_min, CONCERN_MIN
    return round((last.end_min + last.end_max) / 2), CONCERN_SUM


def heat_offsets(crop: str, cycle: Floats) -> tuple[Floats, Floats]:
    """Place a crop's heat window inside a cycle of a given length.

    The window of decision 0007 is given in days of the Concern (2017) stages.
    Its start and length are scaled by the cycle length over the Concern total,
    so the window keeps its share of the season (decision 0013, point 1).

    Returns
    -------
    tuple
        Days from sowing to the start of the window, and its length in days.
        The whole cycle where the report gives no durations.
    """
    window = heat_window(crop)
    total, _ = concern_days(crop)
    if window.kind == "season" or window.start_min is None or total is None:
        return np.zeros_like(cycle), cycle.copy()
    assert window.start_max is not None
    assert window.days_min is not None
    start = (window.start_min + window.start_max) / 2
    days = (window.days_min + (window.days_max or window.days_min)) / 2
    first = np.rint(start * cycle / total)
    length = np.minimum(np.rint(days * cycle / total), cycle - first)
    return first, length


def _variables(group: zarr.Group) -> dict[str, ArrayV3]:
    by_season = ("season", "lat", "lon")
    by_crop = ("crop", "season", "lat", "lon")
    day = {"units": "day"}
    spec: dict[str, tuple[tuple[str, ...], str, int | None, store.Attrs]] = {
        "seasons": (
            ("lat", "lon"),
            "uint8",
            None,
            {"long_name": "Rainy seasons a year: 0, 1 or 2", "units": "1"},
        ),
        "onset": (
            by_season,
            "int16",
            NO_DATE,
            {"long_name": "Usual onset of the rains, days after 1 January", **day},
        ),
        "cessation": (
            by_season,
            "int16",
            NO_DATE,
            {
                "long_name": "Usual cessation of the rains, days after 1 January",
                "comment": "Above 364 where the season ends in the next year.",
                **day,
            },
        ),
        "sowing": (
            by_season,
            "int16",
            NO_DATE,
            {
                "long_name": "Usual day of sowing, days after 1 January",
                "comment": f"The usual onset, plus {SOWING_DELAY} days in West African cells "
                "with one rainy season (decision 0020). Windows start here.",
                **day,
            },
        ),
        "years_with_onset": (
            by_season,
            "uint8",
            None,
            {"long_name": "Years in which the season began", "units": "1"},
        ),
        "years_failed": (
            by_season,
            "uint8",
            None,
            {"long_name": "Years in which the rains did not begin", "units": "1"},
        ),
        "weight": (
            by_season,
            "uint8",
            None,
            {
                "long_name": "Weight of the season in the year's result",
                "units": "1",
                "scale_factor": 0.01,
                "add_offset": 0.0,
                "comment": "Default: equal weights where there are two seasons "
                "(decision 0004, point 3). Shares from statistics are not built.",
            },
        ),
        "cycle_days": (
            by_crop,
            "int16",
            NO_DATE,
            {"long_name": "Days from sowing to maturity", **day},
        ),
        "cycle_source": (
            by_crop,
            "uint8",
            None,
            {
                "long_name": "The rule that set the cycle length",
                "units": "1",
                "flag_values": list(range(len(SOURCE_NAMES))),
                "flag_meanings": " ".join(SOURCE_NAMES),
            },
        ),
        "cycle_class": (
            by_crop,
            "uint8",
            None,
            {
                "long_name": "Maturity class the cycle length is of, counted from the shortest",
                "units": "1",
                "comment": "0 where the crop has no maturity classes or no cycle.",
                "classes": "; ".join(
                    f"{m.crop}: " + ", ".join(f"{k} {n}" for k, n in enumerate(m.classes, 1))
                    for m in load_methods()
                    if len(m.classes) > 1
                ),
            },
        ),
        "heat_start": (
            by_crop,
            "int16",
            NO_DATE,
            {"long_name": "Days from sowing to the start of the heat window", **day},
        ),
        "heat_days": (
            by_crop,
            "int16",
            NO_DATE,
            {"long_name": "Length of the heat window", **day},
        ),
    }
    return {
        name: store.add_variable(
            group, name, dims, dtype, (1, 2, 256, 256)[-len(dims) :], fill, attrs
        )
        for name, (dims, dtype, fill, attrs) in spec.items()
    }


def _climatology(
    cube: zarr.Group, band: slice, bases: Mapping[float, int]
) -> tuple[dict[float, NDArray[np.float32]], Floats]:
    """Return degree days per day of the year for each base, and mean yearly rainfall."""
    valid = np.asarray(store.array_of(cube, "tmax_valid_days")[:, band], dtype=np.float64)
    steps = valid.shape[0]
    years = steps // DEKADS_PER_YEAR
    by_dekad = (years, DEKADS_PER_YEAR, *valid.shape[1:])
    rates: dict[float, NDArray[np.float32]] = {}
    degree = store.array_of(cube, "degree_days") if bases else None
    for base, index in bases.items():
        assert degree is not None
        raw = np.asarray(degree[:, index, band])
        held = raw != NO_DEGREE_DAYS
        total = np.where(held, raw, 0).astype(np.float64).reshape(by_dekad).sum(axis=0) / 100
        days = np.where(held, valid, 0).reshape(by_dekad).sum(axis=0)
        rates[base] = daily_rate(total, days)
    rain = store.array_of(cube, "rain_sum")
    raw_rain = np.asarray(rain[:, band])
    wet = raw_rain != int(rain.fill_value)
    with np.errstate(invalid="ignore"):
        yearly = np.where(
            wet.any(axis=0), np.where(wet, raw_rain, 0).sum(axis=0) / 10 / years, np.nan
        )
    return rates, yearly


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``calendar`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``onset`` and ``dekads``, under their names.
    out
        Directory to fill.

    Returns
    -------
    dict
        For each crop, the cells with a cycle, the median length and the rules
        that set it; kept in the provenance record.

    Raises
    ------
    CheckFailedError
        If the dekadal cube lacks the degree days of a base the methods table
        asks for, or was built on another grid.
    """
    started = time.monotonic()
    methods = load_methods()
    zones = load_cycle_zones(cfg.cycle_zones, cfg.grid()) if cfg.cycle_zones else None
    rice = load_rice_units(cfg.rice_calendar, cfg.grid()) if cfg.rice_calendar else None
    rice_no_age = 0
    warmth_years = (
        (cfg.cycle_zones.first_year, cfg.cycle_zones.last_year) if cfg.cycle_zones else (0, 0)
    )
    seasons = zarr.open_group(inputs["onset"] / ONSET_STORE, mode="r")
    cube = zarr.open_group(inputs["dekads"] / DEKAD_STORE, mode="r")
    grid = cfg.grid()
    wanted = sorted({t for m in methods if m.thermal_times for t in (m.base_c, m.upper_c) if t})
    held = (
        [round(float(b), 1) for b in np.asarray(store.array_of(cube, "base")[:])]
        if "base" in cube
        else []
    )
    missing = [base for base in wanted if base not in held]
    if missing:
        raise CheckFailedError(
            f"the dekadal cube has no degree days above {missing} degC: "
            "add the base to degree_day_bases_c and run dekads again"
        )
    bases = {base: held.index(base) for base in wanted}
    onset, cessation = store.array_of(seasons, "onset"), store.array_of(seasons, "cessation")
    edge, regime = store.array_of(seasons, "edge"), store.array_of(seasons, "regime")
    if onset.shape[2:] != (grid.nrows, grid.ncols):
        raise CheckFailedError("the onset cube is not on the run's grid")
    n_years = int(onset.shape[0])
    needed = min(MIN_YEARS, n_years)
    group = store.create(
        out / STORE,
        grid,
        None,
        {
            "title": f"Season calendar, run {cfg.name}",
            "comment": "Decisions 0013, 0016 and 0020. A window has the same dates every "
            "year: it starts at sowing, which follows the usual onset, the median of the "
            "years' onsets.",
        },
    )
    store.add_axis(group, "season", np.array([1, 2], dtype=np.int32), {"long_name": "Season"})
    store.add_axis(
        group,
        "crop",
        np.arange(len(methods), dtype=np.int32),
        {
            "long_name": "Crop",
            "flag_values": list(range(len(methods))),
            "flag_meanings": " ".join(m.crop for m in methods),
        },
    )
    targets = _variables(group)
    lats, lons = grid.lats(), grid.lons()
    west, east, south, north = WEST_AFRICA
    in_region = (lats[:, None] >= south) & (lats[:, None] <= north)
    in_region = in_region & (lons[None, :] >= west) & (lons[None, :] <= east)
    lengths: dict[str, list[NDArray[np.int16]]] = {m.crop: [] for m in methods}
    sources = np.zeros((len(methods), len(SOURCE_NAMES)), dtype=np.int64)
    by_class = {m.crop: np.zeros(len(m.classes) + 1, dtype=np.int64) for m in methods}
    with_season = np.zeros(2, dtype=np.int64)
    for top in range(0, grid.nrows, ROW_BAND):
        band = slice(top, min(top + ROW_BAND, grid.nrows))
        shape = (band.stop - band.start, grid.ncols)
        first, last, years = usual_dates(
            np.asarray(onset[:, :, band]), np.asarray(cessation[:, :, band]), needed
        )
        failed = ((np.asarray(edge[:, :, band]) & NO_SEASON) > 0).sum(axis=0).astype(np.uint8)
        has = np.isfinite(first)
        with_season += has.sum(axis=(1, 2))
        count = has.sum(axis=0)
        targets["seasons"][band] = count.astype(np.uint8)
        targets["onset"][:, band] = np.where(has, first, NO_DATE).astype(np.int16)
        targets["cessation"][:, band] = np.where(has, last, NO_DATE).astype(np.int16)
        west_african = in_region[band] & (np.asarray(regime[band]) == ANNUAL)
        sown = first.copy()
        sown[0] = first[0] + np.where(west_african, SOWING_DELAY, 0)
        targets["sowing"][:, band] = np.where(has, sown, NO_DATE).astype(np.int16)
        targets["years_with_onset"][:, band] = years
        targets["years_failed"][:, band] = failed
        weight = np.where(has, np.where(count == 2, 50, 100), 0).astype(np.uint8)
        targets["weight"][:, band] = weight
        rates, rain = _climatology(cube, band, bases)
        sahel = west_african & (rain < SAHEL_BELOW_MM)
        savanna = west_african & (rain >= SAHEL_BELOW_MM) & (rain < SAVANNA_BELOW_MM)
        wet = west_african & (rain >= SAVANNA_BELOW_MM)
        band_codes: NDArray[np.uint8] | None = None
        for c, method in enumerate(methods):
            fallback, code = concern_days(method.crop)
            cycle = np.where(has, float(fallback if fallback is not None else DEFAULT_DAYS), np.nan)
            source = np.where(has, code, NONE).astype(np.uint8)
            number = np.zeros((2, *shape), dtype=np.uint8)
            if zones is not None and method.method == "fixed" and method.crop in zones.africa:
                if band_codes is None:
                    band_codes = (
                        zones.codes[band]
                        if zones.codes is not None
                        else warmth_bands(cube, band, warmth_years)
                    )
                zone_days = zones.medians[method.crop][band_codes]
                in_zone = np.isfinite(zone_days)
                trial = np.where(in_zone, zone_days, zones.africa[method.crop])
                trial = np.rint(trial - method.harvest_gap_days)
                for s in range(2):
                    cycle[s] = np.where(has[s], trial, np.nan)
                    source[s] = np.where(has[s], np.where(in_zone, TRIAL_ZONE, TRIAL_AFRICA), NONE)
            if rice is not None and cfg.rice_calendar is not None and method.crop == RICE:
                for s in range(2):
                    found, matched, unknown = riceatlas_days(
                        rice, rice.unit[band], sown[s], cfg.rice_calendar.match_days
                    )
                    use = has[s] & matched
                    cycle[s] = np.where(use, np.rint(found - method.harvest_gap_days), cycle[s])
                    source[s] = np.where(use, RICEATLAS, source[s])
                    if s == 0:
                        rice_no_age += int((use & unknown).sum())
            if method.thermal_times and method.base_c is not None:
                rate = rates[method.base_c].reshape(DAYS, -1)
                if method.upper_c is not None:
                    # Degree days between two temperatures are a difference (decision 0015).
                    rate = rate - rates[method.upper_c].reshape(DAYS, -1)
                for s in range(2):
                    grown = np.stack(
                        [thermal_days(rate, sown[s].ravel(), t) for t in method.thermal_times]
                    ).reshape(-1, *shape)
                    by_length = np.where(grown != NO_DATE, grown, np.nan)
                    if len(method.thermal_times) == 1:
                        picked, fits = by_length[0], np.isfinite(by_length[0])
                    else:
                        room = last[s] + FIT_PAST_END - sown[s]
                        picked, number[s], fits = pick_class(by_length, room)
                        number[s] = np.where(has[s], number[s], 0)
                    reached = np.isfinite(picked)
                    cycle[s] = np.where(has[s], picked, np.nan)
                    source[s] = np.where(
                        has[s] & reached, np.where(fits, THERMAL, THERMAL_PAST), NONE
                    )
            flowering = None
            if method.method == "photoperiod":
                # Season 1 only: both rules are for places with one rainy season.
                ruled = photoperiod_days(sown[0], last[0])
                use = savanna & has[0] & np.isfinite(last[0])
                cycle[0] = np.where(use, ruled, cycle[0])
                source[0] = np.where(use, PHOTOPERIOD, source[0])
                flowering = np.where(use, ruled - FLOWER_TO_MATURITY, np.nan)
                # Above the savanna the length is not changed, only marked (decision 0023).
                source[0] = np.where(wet & has[0], WET_SAVANNA_FIXED, source[0])
                if method.sahel_days is not None:
                    short = np.minimum(method.sahel_days, last[0] + FIT_PAST_END - sown[0])
                    short = np.maximum(short, MIN_TO_FLOWER)
                    use = sahel & has[0] & np.isfinite(last[0])
                    cycle[0] = np.where(use, short, cycle[0])
                    source[0] = np.where(use, SAHEL_FIXED, source[0])
            start, days = heat_offsets(method.crop, cycle)
            if flowering is not None:
                flowered = np.isfinite(flowering)
                start[0] = np.where(flowered, flowering, start[0])
                days[0] = np.where(flowered, FLOWER_TO_MATURITY, days[0])
            ok = np.isfinite(cycle)
            for name, values in (("cycle_days", cycle), ("heat_start", start), ("heat_days", days)):
                targets[name][c, :, band] = np.where(ok, values, NO_DATE).astype(np.int16)
            targets["cycle_source"][c, :, band] = source
            targets["cycle_class"][c, :, band] = number
            by_class[method.crop] += np.bincount(
                number[0][has[0]], minlength=len(method.classes) + 1
            )
            lengths[method.crop].append(cycle[0][ok[0]].astype(np.int16))
            sources[c] += np.bincount(source[0][has[0]], minlength=len(SOURCE_NAMES))
        log.info("calendar: rows %d to %d done", band.start, band.stop)
    store.finish(out / STORE)
    crops: dict[str, JsonValue] = {}
    for c, method in enumerate(methods):
        found = (
            np.concatenate(lengths[method.crop])
            if lengths[method.crop]
            else np.array([], dtype=np.int16)
        )
        crops[method.crop] = {
            "first_season_cells_with_a_cycle": int(found.size),
            "median_days": float(np.median(found)) if found.size else None,
            "p5_days": float(np.percentile(found, 5)) if found.size else None,
            "p95_days": float(np.percentile(found, 95)) if found.size else None,
            "cells_by_source": {
                name: int(n) for name, n in zip(SOURCE_NAMES, sources[c], strict=True) if n
            },
            "cells_by_class": {
                name: int(n)
                for name, n in zip(method.classes, by_class[method.crop][1:], strict=True)
                if len(method.classes) > 1
            },
        }
    return {
        "years_of_onsets": n_years,
        "years_needed_for_a_usual_onset": needed,
        "cells_with_a_first_season": int(with_season[0]),
        "cells_with_a_second_season": int(with_season[1]),
        "methods_table_sha256": hashlib.sha256(_table_bytes()).hexdigest(),
        "cycle_zones": None
        if cfg.cycle_zones is None
        else {
            "table_sha256": cfg.cycle_zones.table_sha256,
            "grid_sha256": cfg.cycle_zones.grid_sha256,
            "zones": "from the grid file"
            if cfg.cycle_zones.grid
            else "CC4A warmth bands from this run's dekadal cube (cc4a_hazards.zones)",
        },
        "rice_calendar": None
        if cfg.rice_calendar is None
        else {
            "sha256": cfg.rice_calendar.sha256,
            "match_days": cfg.rice_calendar.match_days,
            "first_season_cells_without_seedling_age": rice_no_age,
        },
        "crops": crops,
        "seconds": round(time.monotonic() - started, 1),
    }
