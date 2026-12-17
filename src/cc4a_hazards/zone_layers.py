"""Stage ``zones``: CC4A climate zones of every cell (decision 0029).

From the run's dekadal cube (``dekads``) and rainy seasons (``onset``), over the climate
years of :mod:`cc4a_hazards.zones` (1991 to 2020), each cell gets:

- **values**: growing degree days above 0 degC a year (``gdd0``, the definition in
  :func:`cc4a_hazards.zones.yearly_degree_days`); yearly rainfall (``rain_mm``) and
  Hargreaves reference evapotranspiration (``pet_mm``, Hargreaves and Samani 1985, from the
  dekadal means of the corrected maximum and minimum and the extraterrestrial radiation of
  FAO-56) and their ratio, the aridity index (``aridity``); mean temperature (``tmean_c``);
  temperature seasonality, the standard deviation (n - 1) of the twelve monthly means
  (``tseason_c``); the coldest monthly mean brought to sea level at 0.55 degC per 100 m
  (``tmin_month_sl_c``); the length of the growing period from a dekadal water balance and
  its mean temperature (``lgp_days``, ``lgp_tmean_c``); the rainfall regime and the harmonic
  ratio behind it, from ``onset`` (``regime``, ``harmonic_ratio``); and the mean ETOPO 2022
  height (``height_m``);
- **classes** (0 = no value): ``thermal4``, the warmth band of
  :func:`cc4a_hazards.zones.warmth_band`; ``moisture4``, UNEP's aridity classes;
  ``modality``, one or two rainy seasons; ``cc4a32``, the named CC4A zone, warmth x 100 +
  dryness x 10 + seasons; ``gyga``, the Global Yield Gap Atlas climate zone with the atlas's
  own class limits (van Wart et al. 2013); and ``aez_fao``, the FAO/TAC agro-ecological
  zone in HarvestChoice's eight-class form, coded as HarvestChoice's value + 1.

Climatologies are built per dekad of the year (:func:`cc4a_hazards.zones.per_dekad_of_year`)
so a missing day does not bias a total. The water balance runs dekad by dekad over the
climate years, with the first year run once before to fill the store: a dekad belongs to
the growing period where actual evapotranspiration reaches half the reference, with up to
100 mm held in the soil, and the mean temperature is above 5 degC (FAO). A cell without a
value in any dekad of the year has no values and no classes, and so has a cell outside the
countries of the ``zone_countries`` setting, where the run sets it (``country`` gives each
cell's country). The output is ``zones.zarr``.
"""

from __future__ import annotations

import hashlib
import io
import logging
import math
import time
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from zarr.types import ArrayV3

from cc4a_hazards import relief, store
from cc4a_hazards.config import RunConfig, ZoneCountries, data_root
from cc4a_hazards.dekad_cube import STORE as DEKADS_STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR
from cc4a_hazards.errors import CheckFailedError, MissingInputError
from cc4a_hazards.grid import Grid
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.tmax_offset import ROUGH_DEG, relief_values
from cc4a_hazards.zones import (
    CLIMATE_YEARS,
    NO_ZONE,
    WARMTH_BASE_C,
    YEAR_DAYS,
    dekad_mean_lengths,
    per_dekad_of_year,
    warmth_band,
    yearly_degree_days,
)

log = logging.getLogger(__name__)

STORE = "zones.zarr"
YEARS = CLIMATE_YEARS
"""The climate years; tests on short synthetic sources change it."""
ROW_BAND = 100
"""Rows worked at a time."""
CHUNKS = (256, 256)
SOLAR_MJ = 0.0820
"""Solar constant, MJ per square metre per minute (FAO-56)."""
SOIL_STORE_MM = 100.0
"""Water the soil holds for the growing period (FAO)."""
LGP_SHARE = 0.5
LGP_MIN_C = 5.0
LAPSE_C_PER_M = 0.0055
"""Lapse rate for the subtropics test: 0.55 degC per 100 m."""

GYGA_GDD = (2670.0, 3169.0, 3791.0, 4829.0, 5949.0, 7111.0, 8564.0, 9311.0, 9850.0)
"""Upper limits of the Atlas's degree-day classes 1 to 9 (yieldgap.com, read 15 Dec 2026)."""
GYGA_AI = (0.2695, 0.3893, 0.4791, 0.5689, 0.6588, 0.7785, 0.8685, 1.0181, 1.2876)
GYGA_TS_C = (3.832, 8.355)
"""WorldClim Bio4 limits 3832 and 8355 (degC x 10 x 100), in degC."""
UNEP_AI = (0.2, 0.5, 0.65)
"""Arid (hyper-arid merged in), semi-arid, dry sub-humid, humid (UNEP, in Zomer et al. 2022)."""
LGP_DAYS = (75.0, 180.0, 270.0)
"""FAO/TAC moisture regimes by growing period: arid, semi-arid, sub-humid, humid."""
WARM_C = 20.0
SUBTROPICS_C = 18.0
TWO_SEASONS = 2
"""The ``onset`` regime of a cell with two rainy seasons."""

VALUES = ("gdd0", "rain_mm", "pet_mm", "aridity", "tmean_c", "tseason_c", "tmin_month_sl_c",
          "lgp_days", "lgp_tmean_c", "height_m", "regime", "harmonic_ratio")  # fmt: skip
CLASSES = ("thermal4", "moisture4", "modality", "cc4a32", "gyga", "aez_fao", "country")
UNITS = {"gdd0": "K d", "rain_mm": "mm", "pet_mm": "mm", "aridity": "1", "tmean_c": "degC",
         "tseason_c": "degC", "tmin_month_sl_c": "degC", "lgp_days": "d", "lgp_tmean_c": "degC",
         "height_m": "m", "regime": "1", "harmonic_ratio": "1"}  # fmt: skip
NAMES = {
    "gdd0": "Growing degree days above 0 degC a year",
    "rain_mm": "Rainfall a year",
    "pet_mm": "Hargreaves reference evapotranspiration a year",
    "aridity": "Aridity index: rainfall over reference evapotranspiration",
    "tmean_c": "Mean temperature",
    "tseason_c": "Standard deviation of the twelve monthly mean temperatures",
    "tmin_month_sl_c": "Coldest monthly mean temperature brought to sea level",
    "lgp_days": "Length of growing period a year",
    "lgp_tmean_c": "Mean temperature of the growing period",
    "height_m": "Mean height of the cell, ETOPO 2022",
    "regime": "Rainfall regime from the onset stage: 0 dry, 1 one rainy season, 2 two",
    "harmonic_ratio": "Second over first harmonic of the mean annual rainfall cycle",
    "thermal4": "Warmth band: 1 cool, 2 moderately cool, 3 warm, 4 hot",
    "moisture4": "Dryness class: 1 arid, 2 semi-arid, 3 dry sub-humid, 4 humid",
    "modality": "Rainy seasons a year: 1 or 2",
    "cc4a32": "CC4A climate zone: warmth x 100 + dryness x 10 + rainy seasons",
    "gyga": "Global Yield Gap Atlas climate zone: GDD class x 1000 + (aridity class - 1) x 100 "
    "+ seasonality class",
    "aez_fao": "FAO agro-ecological zone, HarvestChoice's eight classes plus subtropics, value + 1",
    "country": "Country index of zone_countries (see the iso3 attribute); 0 outside them",
}

Floats = NDArray[np.float64]
Fetch = Callable[[float, float, float, float, int], relief.Relief]


def classify(values: Floats, upper: tuple[float, ...]) -> NDArray[np.int64]:
    """Return class 1 to ``len(upper) + 1``: the first upper limit the value does not exceed."""
    out: NDArray[np.int64] = np.searchsorted(np.asarray(upper), values, side="left") + 1
    return out


def extraterrestrial_mm(lats: Floats, doy: Floats) -> Floats:
    """Return daily extraterrestrial radiation as mm of water, ``(day, lat)`` (FAO-56 eq. 21)."""
    phi = np.radians(lats)[None, :]
    day = doy[:, None]
    dr = 1 + 0.033 * np.cos(2 * math.pi * day / 365)
    delta = 0.409 * np.sin(2 * math.pi * day / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1, 1))
    ra = (
        (24 * 60 / math.pi)
        * SOLAR_MJ
        * dr
        * (ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws))
    )
    out: Floats = ra / 2.45
    return out


def hargreaves_mm(tmax: Floats, tmin: Floats, ra_mm: Floats) -> Floats:
    """Return reference evapotranspiration in mm a day (Hargreaves and Samani 1985)."""
    out: Floats = 0.0023 * ra_mm * ((tmax + tmin) / 2 + 17.8) * np.sqrt(np.maximum(tmax - tmin, 0))
    return out


def mid_days(lengths: Floats) -> Floats:
    """Return the day of the year at the middle of each dekad, from the dekads' lengths."""
    starts = np.concatenate([[0.0], np.cumsum(lengths[:-1])])
    out: Floats = starts + lengths / 2 + 0.5
    return out


def growing_period(
    rain: Floats, demand: Floats, tmean: Floats, days: Floats
) -> tuple[Floats, Floats]:
    """Run the dekadal water balance and return the mean growing days a year and their warmth.

    Parameters
    ----------
    rain, demand
        Rainfall and reference evapotranspiration of each dekad in mm, ``(step, ...)``, whole
        years from January. ``nan`` counts as 0.
    tmean
        Mean temperature of each dekad, degC.
    days
        Length of each dekad, days, ``(step,)``.

    Returns
    -------
    tuple
        Mean growing days a year, and the mean temperature over them (``nan`` where none).
    """
    store_mm = np.zeros(rain.shape[1:])
    grow = np.zeros(rain.shape[1:])
    warmth = np.zeros(rain.shape[1:])
    steps = [*range(DEKADS_PER_YEAR), *range(rain.shape[0])]
    for n, k in enumerate(steps):
        p, e = np.nan_to_num(rain[k]), np.nan_to_num(demand[k])
        actual = np.minimum(e, p + store_mm)
        store_mm = np.clip(store_mm + p - actual, 0, SOIL_STORE_MM)
        if n < DEKADS_PER_YEAR:
            continue  # the first year once more, to fill the store
        counts = (actual >= LGP_SHARE * e) & (e > 0) & (tmean[k] > LGP_MIN_C)
        grow += np.where(counts, days[k], 0)
        warmth += np.where(counts, np.nan_to_num(tmean[k]) * days[k], 0)
    years = rain.shape[0] / DEKADS_PER_YEAR
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_c: Floats = np.where(grow > 0, warmth / grow, np.nan)
    out: Floats = grow / years
    return out, mean_c


def zone_codes(v: Mapping[str, Floats]) -> dict[str, NDArray[np.int64]]:
    """Return every class layer from the values; 0 where a value is missing."""
    ok = np.ones(np.shape(v["gdd0"]), dtype=bool)
    for key in ("gdd0", "aridity", "tseason_c", "lgp_days", "tmin_month_sl_c"):
        ok &= np.isfinite(v[key])
    thermal = warmth_band(v["gdd0"] / YEAR_DAYS).astype(np.int64)
    moisture = classify(v["aridity"], UNEP_AI)
    modality = np.where(v["regime"] == TWO_SEASONS, 2, 1)
    gyga = (
        classify(v["gdd0"], GYGA_GDD) * 1000
        + (classify(v["aridity"], GYGA_AI) - 1) * 100
        + classify(v["tseason_c"], GYGA_TS_C)
    )
    warm = np.where(np.isfinite(v["lgp_tmean_c"]), v["lgp_tmean_c"] > WARM_C, v["tmean_c"] > WARM_C)
    regime = 4 - (classify(v["lgp_days"], LGP_DAYS) - 1)  # 1 humid ... 4 arid
    aez = np.where(v["tmin_month_sl_c"] < SUBTROPICS_C, 4, np.where(warm, regime - 1, regime + 4))
    codes = {
        "thermal4": thermal,
        "moisture4": moisture,
        "modality": modality,
        "cc4a32": thermal * 100 + moisture * 10 + modality,
        "gyga": gyga,
        "aez_fao": aez + 1,
    }
    return {k: np.where(ok, c, NO_ZONE).astype(np.int64) for k, c in codes.items()}


def load_countries(fix: ZoneCountries, grid: Grid) -> tuple[NDArray[np.int16], list[str]]:
    """Read the country grid and cut it to the run's box.

    Returns
    -------
    tuple
        The country index of every cell of the box (0 outside the countries kept), and the
        ISO3 code of each index, index 1 first.

    Raises
    ------
    MissingInputError
        If the file is not under ``inputs/`` in the data root.
    CheckFailedError
        If its checksum differs from the settings, or it does not cover the run's box on
        the same grid lines.
    """
    path = data_root() / "inputs" / fix.grid
    if not path.is_file():
        raise MissingInputError(f"the zone-country input {path} is missing")
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != fix.sha256:
        raise CheckFailedError(f"{path} has SHA-256 {digest}, not {fix.sha256} as the settings say")
    held = np.load(io.BytesIO(blob))
    res, west, north = float(held["res"]), float(held["west"]), float(held["north"])
    codes = np.asarray(held["codes"], dtype=np.int16)
    col = (grid.west - west) / res
    row0 = (north - grid.north) / res
    if (
        abs(res - grid.res) > 1e-9
        or abs(col - round(col)) > 1e-6
        or abs(row0 - round(row0)) > 1e-6
        or round(col) < 0
        or round(row0) < 0
        or round(row0) + grid.nrows > codes.shape[0]
        or round(col) + grid.ncols > codes.shape[1]
    ):
        raise CheckFailedError("the country grid does not cover the run's box on its grid lines")
    r, c = round(row0), round(col)
    return codes[r : r + grid.nrows, c : c + grid.ncols], [str(x) for x in held["iso3"]]


def _span(cube: zarr.Group) -> slice:
    dates = store.dates_of(cube)
    year_of = dates.astype("datetime64[Y]").astype(int) + 1970
    steps = np.flatnonzero((year_of >= YEARS[0]) & (year_of <= YEARS[1]))
    if steps.size != (YEARS[1] - YEARS[0] + 1) * DEKADS_PER_YEAR:
        raise CheckFailedError(
            f"the dekadal cube does not hold every dekad of {YEARS[0]}-{YEARS[1]}"
        )
    return slice(int(steps[0]), int(steps[-1]) + 1)


def _sum(cube: zarr.Group, name: str, span: slice, rows: slice) -> tuple[Floats, Floats]:
    """Return a dekadal sum in its units and its valid days (0 where it has no value)."""
    days = np.asarray(store.array_of(cube, f"{name}_valid_days")[span, rows], dtype=np.float64)
    raw = np.asarray(store.array_of(cube, f"{name}_sum")[span, rows], dtype=np.float64)
    return np.where(days > 0, raw / 10, 0.0), days


def band_values(cube: zarr.Group, rows: slice, lats: Floats) -> dict[str, Floats]:
    """Return the climate values of a band of rows (all but height and rainy seasons)."""
    span = _span(cube)
    lengths = dekad_mean_lengths(*YEARS)
    length = lengths[:, None, None]
    ra = extraterrestrial_mm(lats, mid_days(lengths))[:, :, None]
    rain_sum, rain_days = _sum(cube, "rain", span, rows)
    tmax_sum, tmax_days = _sum(cube, "tmax", span, rows)
    tmin_sum, tmin_days = _sum(cube, "tmin", span, rows)
    rain = per_dekad_of_year(rain_sum, rain_days)
    tmax = per_dekad_of_year(tmax_sum, tmax_days)
    tmin = per_dekad_of_year(tmin_sum, tmin_days)
    tmean = (tmax + tmin) / 2
    v: dict[str, Floats] = {"gdd0": yearly_degree_days(cube, rows, WARMTH_BASE_C, YEARS)}
    v["rain_mm"] = (rain * length).sum(axis=0)
    v["pet_mm"] = (hargreaves_mm(tmax, tmin, ra) * length).sum(axis=0)
    month_days = length.reshape(12, 3, 1, 1).sum(axis=1)
    monthly = (tmean * length).reshape(12, 3, *tmean.shape[1:]).sum(axis=1) / month_days
    v["tmean_c"] = (tmean * length).sum(axis=0) / lengths.sum()
    v["tseason_c"] = monthly.std(axis=0, ddof=1)
    v["tmin_month_c"] = monthly.min(axis=0)
    bad = ~np.isfinite(rain).all(axis=0) | ~np.isfinite(tmean).all(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        v["aridity"] = v["rain_mm"] / v["pet_mm"]
        tx = np.where(tmax_days > 0, tmax_sum / np.maximum(tmax_days, 1), np.nan)
        tn = np.where(tmin_days > 0, tmin_sum / np.maximum(tmin_days, 1), np.nan)
    nyears = YEARS[1] - YEARS[0] + 1
    days = np.tile(lengths, nyears)
    p = np.where(rain_days > 0, rain_sum, np.nan)
    demand = hargreaves_mm(tx, tn, np.tile(ra, (nyears, 1, 1))) * days[:, None, None]
    v["lgp_days"], v["lgp_tmean_c"] = growing_period(p, demand, (tx + tn) / 2, days)
    return {k: np.where(bad, np.nan, a) for k, a in v.items()}


def _write(
    targets: Mapping[str, ArrayV3], rows: slice, v: Mapping[str, Floats], country: NDArray[np.int16]
) -> None:
    keep = country > 0
    for name in VALUES:
        targets[name][rows] = np.where(keep, v[name], np.nan).astype(np.float32)
    for name, codes in zone_codes(v).items():
        targets[name][rows] = np.where(keep, codes, NO_ZONE).astype(np.int16)
    targets["country"][rows] = np.where(keep & (v["gdd0"] == v["gdd0"]), country, NO_ZONE)


def build(
    cfg: RunConfig, inputs: Mapping[str, Path], out: Path, fetch: Fetch = relief.fetch
) -> dict[str, JsonValue]:
    """Build the output of the ``zones`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``dekads`` and ``onset``, under their names.
    out
        Directory to fill.
    fetch
        Reads the relief model, through the tile cache. Tests pass their own.

    Returns
    -------
    dict
        Cells with values, and the zones present in each class layer.

    Raises
    ------
    CheckFailedError
        If the cube lacks degree days above 0 degC or a dekad of the climate years.
    """
    started = time.monotonic()
    cube = zarr.open_group(inputs["dekads"] / DEKADS_STORE, mode="r")
    seasons = zarr.open_group(inputs["onset"] / ONSET_STORE, mode="r")
    grid = cfg.grid()
    lats_all = grid.lats()
    if cfg.zone_countries is None:
        country_all, iso3 = np.ones((grid.nrows, grid.ncols), dtype=np.int16), ["all"]
    else:
        country_all, iso3 = load_countries(cfg.zone_countries, grid)
    group = store.create(
        out / STORE,
        grid,
        None,
        {
            "title": f"CC4A climate zones, run {cfg.name}",
            "comment": f"Decision 0029. Climate years {YEARS[0]}-{YEARS[1]}.",
        },
    )
    targets = {
        name: store.add_variable(
            group, name, ("lat", "lon"), "float32", CHUNKS, None,
            {"long_name": NAMES[name], "units": UNITS[name]},
        )
        for name in VALUES
    }  # fmt: skip
    targets |= {
        name: store.add_variable(
            group, name, ("lat", "lon"), "int16", CHUNKS, NO_ZONE,
            {"long_name": NAMES[name], "units": "1"}
            | ({"iso3": " ".join(iso3)} if name == "country" else {}),
        )
        for name in CLASSES
    }  # fmt: skip
    m = ROUGH_DEG + relief.STEP
    heights, zlats, zlons = fetch(grid.south - m, grid.north + m, grid.west - m, grid.east + m, 1)
    regime_all = np.asarray(store.array_of(seasons, "regime")[:], dtype=np.float64)
    ratio_all = np.asarray(store.array_of(seasons, "harmonic_ratio")[:], dtype=np.float64)
    lons = grid.lons()
    for top in range(0, grid.nrows, ROW_BAND):
        rows = slice(top, min(top + ROW_BAND, grid.nrows))
        v = band_values(cube, rows, lats_all[rows])
        land = np.isfinite(v["rain_mm"])
        la, lo = np.meshgrid(lats_all[rows], lons, indexing="ij")
        height = np.full(land.shape, np.nan)
        if land.any():
            height[land] = relief_values(heights, zlats, zlons, la[land], lo[land], grid.res)[
                "cell_height_m"
            ]
        v["height_m"] = height
        v["tmin_month_sl_c"] = v.pop("tmin_month_c") + LAPSE_C_PER_M * np.maximum(height, 0)
        v["regime"] = np.where(land, regime_all[rows], np.nan)
        v["harmonic_ratio"] = np.where(land, ratio_all[rows], np.nan)
        _write(targets, rows, v, country_all[rows])
        log.info("zones: rows %d to %d done", rows.start, rows.stop)
    store.finish(out / STORE)
    summary: dict[str, JsonValue] = {
        "climate_years": [YEARS[0], YEARS[1]],
        "countries": None if cfg.zone_countries is None else len(iso3),
    }
    for name in ("cc4a32", "gyga", "aez_fao"):
        codes = np.asarray(store.array_of(group, name)[:])
        summary[f"{name}_zones_present"] = int(np.unique(codes[codes != NO_ZONE]).size)
    summary["cells_with_zones"] = int((np.asarray(store.array_of(group, "cc4a32")[:]) > 0).sum())
    summary["seconds"] = round(time.monotonic() - started, 1)
    return summary
