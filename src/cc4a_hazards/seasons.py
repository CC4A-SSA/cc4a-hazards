"""The ``seasons`` stage: each crop's hazard metrics by season and year (decision 0026).

For every crop of the calendar, season and year the stage sums the dekadal cube over the
crop's windows, which have the same dates every year (decision 0016):

- ``drought_rain``: rainfall over the drought window;
- ``heat_degree_days``: degree days above the heat row's base over the heat window;
- ``heat_beyond_valid_range``: that sum against the loss function's range (decision 0022).

The loss row, its base and its window come from the snapshot of the CC4A evidence table
(:mod:`cc4a_hazards.validity`). It also writes the start flags of each season and year
(decision 0019) and a flag for cells whose minimum temperature is suspect near water
(decision 0025).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import logging
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from scipy import ndimage
from zarr.types import ArrayV3

from cc4a_hazards import probability, store, validity
from cc4a_hazards.config import RunConfig
from cc4a_hazards.dekad_cube import NO_DEGREE_DAYS
from cc4a_hazards.dekad_cube import STORE as DEKAD_STORE
from cc4a_hazards.dekads import DEKADS_PER_YEAR, days_in_dekad, dekad_start
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.onset import NO_DATE, NO_SEASON
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.season_calendar import STORE as CALENDAR_STORE
from cc4a_hazards.season_calendar import _table_bytes as methods_table_bytes
from cc4a_hazards.season_calendar import load_methods

log = logging.getLogger(__name__)

STORE: Final = "seasons.zarr"
ROW_BAND: Final = 16
"""Rows worked on at a time: a band holds the whole record of its cells."""
LATE_START_DAYS: Final = 20
"""A season starts late when its onset is more than this after the usual onset (0019)."""
NEAR_WATER_CELLS: Final = 4
"""Cells within this many cells of a cell without temperature are near the sea (0025)."""
NARROW_RANGE_C: Final = 6.0
"""A mean daily range under this marks a suspect minimum (decision 0025)."""

ON_TIME, LATE, FAILED, NO_USUAL = 0, 1, 2, 255
NEAR_SEA, NARROW_RANGE = 1, 2
INT_FILL: Final = int(np.iinfo(np.int32).min)

Floats = NDArray[np.float64]


def dekad_midpoints() -> Floats:
    """Midpoints of the dekads of two years, in days after 1 January of the first.

    Days follow the onset stage: 365 a year, 29 February left out.
    """
    mids: list[float] = []
    for offset, year in enumerate((2001, 2002)):
        for dekad in range(1, DEKADS_PER_YEAR + 1):
            first = (dekad_start(year, dekad) - dt.date(year, 1, 1)).days + 365 * offset
            mids.append(first + days_in_dekad(year, dekad) / 2)
    return np.array(mids)


MIDPOINTS: Final = dekad_midpoints()


def window_dekads(first: Floats, end: Floats) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """First and one-past-last dekad of windows, counted from the season year's first dekad.

    A dekad is in a window when its midpoint falls on or after ``first`` and before
    ``end`` (days after 1 January of the season year). Windows without a start give
    an empty range.
    """
    ok = np.isfinite(first) & np.isfinite(end)
    s = np.searchsorted(MIDPOINTS, np.where(ok, first, 0.0), side="left")
    e = np.searchsorted(MIDPOINTS, np.where(ok, end, 0.0), side="left")
    return np.where(ok, s, 0).astype(np.int64), np.where(ok, e, 0).astype(np.int64)


def window_sums(
    values: Floats,
    held: NDArray[np.bool_],
    start: NDArray[np.int64],
    stop: NDArray[np.int64],
    year_starts: NDArray[np.int64],
) -> Floats:
    """Sum dekads ``start`` to ``stop`` (exclusive) of each season year, per cell.

    Parameters
    ----------
    values
        Dekadal values, ``(dekads, cells)``.
    held
        Where a dekad has data.
    start, stop
        Window per cell, in dekads from the season year's first dekad: ``(cells,)`` for
        the same window every year, or ``(years, cells)`` for a window per year.
    year_starts
        Index along ``values`` of the first dekad of each season year.

    Returns
    -------
    numpy.ndarray
        ``(years, cells)``. ``NaN`` where the window is empty, holds a dekad without
        data, or runs past the end of the record.
    """
    steps, cells = values.shape
    years = year_starts.size
    total = np.zeros((steps + 1, cells))
    np.cumsum(np.where(held, values, 0.0), axis=0, out=total[1:])
    gaps = np.zeros((steps + 1, cells), dtype=np.int64)
    np.cumsum(~held, axis=0, out=gaps[1:])
    out = np.full((years, cells), np.nan)
    column = np.arange(cells)
    for year, base in enumerate(year_starts):
        lo = start[year] if start.ndim == 2 else start
        hi = stop[year] if stop.ndim == 2 else stop
        first = base + lo
        last = base + hi
        ok = (hi > lo) & (last <= steps)
        first, last = np.where(ok, first, 0), np.where(ok, last, 0)
        whole = ok & (gaps[last, column] == gaps[first, column])
        out[year] = np.where(whole, total[last, column] - total[first, column], np.nan)
    return out


def start_flags(
    onsets: NDArray[np.integer], edges: NDArray[np.integer], usual: Floats
) -> NDArray[np.uint8]:
    """Flag each year's start against the usual onset (decision 0019).

    Parameters
    ----------
    onsets, edges
        The onset stage's onset and edge flags, ``(years, cells)``.
    usual
        The calendar's usual onset, ``(cells,)``; ``NaN`` where there is no usual season.
    """
    failed = ((edges & NO_SEASON) > 0) | (onsets == NO_DATE)
    late = ~failed & (onsets > usual + LATE_START_DAYS)
    flags = np.where(failed, FAILED, np.where(late, LATE, ON_TIME))
    return np.where(np.isfinite(usual), flags, NO_USUAL).astype(np.uint8)


def near_water(has_temperature: NDArray[np.bool_], mean_range: Floats) -> NDArray[np.uint8]:
    """Flag cells whose minimum temperature is suspect near water (decision 0025).

    Bit 1: within ``NEAR_WATER_CELLS`` of a cell of the box without temperature. Bit 2:
    a mean daily range under ``NARROW_RANGE_C``. Cells without temperature get 0.
    """
    flags = np.zeros(has_temperature.shape, dtype=np.uint8)
    if (~has_temperature).any():
        distance = ndimage.distance_transform_edt(has_temperature)
        flags |= np.where(distance <= NEAR_WATER_CELLS, NEAR_SEA, 0).astype(np.uint8)
    flags |= np.where(mean_range < NARROW_RANGE_C, NARROW_RANGE, 0).astype(np.uint8)
    return np.where(has_temperature, flags, 0).astype(np.uint8)


def windows(
    row: validity.LossRow,
    sowing: Floats,
    cycle: Floats,
    heat_start: Floats,
    heat_days: Floats,
) -> tuple[Floats, Floats]:
    """First day and end of a row's window, in days after 1 January of the season year.

    The row's own shares of the cycle where it has them; its own days from sowing,
    cut at the end of the cycle (decision 0031); otherwise the calendar's heat window
    for heat and the whole cycle for drought (decision 0026, point 3).
    """
    if row.day_window is not None:
        offset, length = row.day_window
        opens = sowing + offset
        return opens, np.maximum(opens, sowing + np.minimum(offset + length, cycle))
    if row.window is not None:
        start, end = row.window
        return sowing + np.rint(start * cycle), sowing + np.rint(end * cycle)
    if row.hazard == "heat":
        return sowing + heat_start, sowing + heat_start + heat_days
    return sowing, sowing + cycle


def _window_text(row: validity.LossRow) -> JsonValue:
    """How the stage report names a row's window."""
    if row.day_window is not None:
        first, length = row.day_window
        return f"sowing + {first:g} d to sowing + {first + length:g} d, cut at the cycle end"
    if row.window is not None:
        return [row.window[0], row.window[1]]
    return "calendar heat window" if row.hazard == "heat" else "whole cycle"


def _days(values: NDArray[np.integer]) -> Floats:
    return np.where(values == NO_DATE, np.nan, values).astype(np.float64)


def _variables(group: zarr.Group, years: int) -> dict[str, ArrayV3]:
    by_crop = ("crop", "season", "year", "lat", "lon")
    chunks = (1, 1, years, ROW_BAND, 256)
    spec: dict[str, tuple[tuple[str, ...], str, int | None, store.Attrs]] = {
        "drought_rain": (
            by_crop,
            "int32",
            INT_FILL,
            {
                "long_name": "Rainfall over the drought window",
                "units": "mm",
                "scale_factor": 0.1,
                "add_offset": 0.0,
            },
        ),
        "heat_degree_days": (
            by_crop,
            "int32",
            INT_FILL,
            {
                "long_name": "Degree days above the heat row's base over the heat window",
                "units": "degC day",
                "scale_factor": 0.01,
                "add_offset": 0.0,
            },
        ),
        "heat_beyond_valid_range": (
            by_crop,
            "int8",
            None,
            {
                k: v
                for k, v in validity.flag_attrs(None).items()
                if k in ("long_name", "units", "flag_values", "flag_meanings", "comment")
            },
        ),
        "start_flag": (
            ("season", "year", "lat", "lon"),
            "uint8",
            None,
            {
                "long_name": "Start of the season against the usual onset (decision 0019)",
                "units": "1",
                "flag_values": [ON_TIME, LATE, FAILED, NO_USUAL],
                "flag_meanings": "on_time late failed no_usual_season",
                "comment": f"Late: onset more than {LATE_START_DAYS} days after the usual onset.",
            },
        ),
        "tmin_near_water": (
            ("lat", "lon"),
            "uint8",
            None,
            {
                "long_name": "Minimum temperature suspect near water (decision 0025)",
                "units": "1",
                "flag_masks": [NEAR_SEA, NARROW_RANGE],
                "flag_meanings": "near_sea narrow_daily_range",
                "comment": f"Bit 1: within {NEAR_WATER_CELLS} cells of a cell without "
                f"temperature. Bit 2: mean daily range under {NARROW_RANGE_C} degC.",
            },
        ),
    }
    return {
        name: store.add_variable(group, name, dims, dtype, chunks[-len(dims) :], fill, attrs)
        for name, (dims, dtype, fill, attrs) in spec.items()
    }


def _scaled(values: Floats, scale: float) -> NDArray[np.int32]:
    return np.where(np.isfinite(values), np.rint(values / scale), INT_FILL).astype(np.int32)


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``seasons`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``calendar``, ``onset`` and ``dekads``.
    out
        Directory to fill.

    Returns
    -------
    dict
        Rows and windows used per crop, cells flagged, and the sources' checksums.

    Raises
    ------
    CheckFailedError
        If the cube lacks the degree days of a heat row's base, or the inputs are not
        on the run's grid or do not cover the same years.
    """
    started = time.monotonic()
    methods = load_methods()
    rows = validity.load_rows()
    table = validity.load_table()
    calendar = zarr.open_group(inputs["calendar"] / CALENDAR_STORE, mode="r")
    onset = zarr.open_group(inputs["onset"] / ONSET_STORE, mode="r")
    cube = zarr.open_group(inputs["dekads"] / DEKAD_STORE, mode="r")
    grid = cfg.grid()
    crops = str(store.array_of(calendar, "crop").attrs["flag_meanings"]).split()
    if crops != [m.crop for m in methods]:
        raise CheckFailedError("the calendar was built from another methods table")
    if store.array_of(calendar, "sowing").shape[1:] != grid.shape:
        raise CheckFailedError("the calendar is not on the run's grid")
    years = np.asarray(store.array_of(onset, "year")[:])
    steps = int(store.array_of(cube, "rain_sum").shape[0])
    cube_first = int(store.dates_of(cube)[0].astype("datetime64[Y]").astype(int)) + 1970
    year_starts = ((years - cube_first) * DEKADS_PER_YEAR).astype(np.int64)
    if steps % DEKADS_PER_YEAR or year_starts.min() < 0 or year_starts.max() >= steps:
        raise CheckFailedError("the dekadal cube does not cover the onset stage's years")
    held_bases = (
        [round(float(b), 1) for b in np.asarray(store.array_of(cube, "base")[:])]
        if "base" in cube
        else []
    )
    used = {
        m.crop: {h: validity.row_for(rows, m.crop, h) for h in ("drought", "heat")} for m in methods
    }
    wanted = sorted({r.base_c for by in used.values() if (r := by["heat"]) and r.base_c})
    missing = [b for b in wanted if b not in held_bases]
    heat_rows_without_base = [
        c for c, by in used.items() if by["heat"] and by["heat"].base_c is None
    ]
    if missing or heat_rows_without_base:
        raise CheckFailedError(
            f"heat rows need degree days above {missing} degC that the cube lacks, or have "
            f"no base ({heat_rows_without_base}): add the base to degree_day_bases_c"
        )
    group = store.create(
        out / STORE,
        grid,
        None,
        {
            "title": f"Hazard metrics by crop, season and year, run {cfg.name}",
            "comment": "Decision 0026. Windows have the same dates every year; the season "
            "year is the year of sowing.",
        },
    )
    store.add_axis(group, "season", np.array([1, 2], dtype=np.int32), {"long_name": "Season"})
    store.add_axis(group, "year", years.astype(np.int32), {"long_name": "Season year"})
    store.add_axis(
        group,
        "crop",
        np.arange(len(methods), dtype=np.int32),
        {
            "long_name": "Crop",
            "flag_values": list(range(len(methods))),
            "flag_meanings": " ".join(crops),
        },
    )
    targets = _variables(group, years.size)
    rain = store.array_of(cube, "rain_sum")
    rain_fill = int(rain.fill_value)
    degree = store.array_of(cube, "degree_days") if wanted else None
    has_temperature = np.zeros(grid.shape, dtype=bool)
    mean_range = np.full(grid.shape, np.nan)
    flagged = {m.crop: [0, 0] for m in methods}
    for top in range(0, grid.nrows, ROW_BAND):
        band = slice(top, min(top + ROW_BAND, grid.nrows))
        shape = (band.stop - band.start, grid.ncols)
        cells = shape[0] * shape[1]
        raw_rain = np.asarray(rain[:, band]).reshape(steps, cells)
        rain_held = raw_rain != rain_fill
        rain_mm = raw_rain / 10
        dd: dict[float, tuple[Floats, NDArray[np.bool_]]] = {}
        for base in wanted:
            assert degree is not None
            raw = np.asarray(degree[:, held_bases.index(base), band]).reshape(steps, cells)
            dd[base] = (raw / 100, raw != NO_DEGREE_DAYS)
        tmax_days = np.asarray(store.array_of(cube, "tmax_valid_days")[:, band], dtype=np.float64)
        tmin_days = np.asarray(store.array_of(cube, "tmin_valid_days")[:, band], dtype=np.float64)
        tmax = np.asarray(store.array_of(cube, "tmax_sum")[:, band], dtype=np.float64)
        tmin = np.asarray(store.array_of(cube, "tmin_sum")[:, band], dtype=np.float64)
        has_temperature[band] = tmax_days.sum(axis=0) > 0
        with np.errstate(invalid="ignore", divide="ignore"):
            mean_range[band] = (
                np.where(tmax_days > 0, tmax, 0).sum(axis=0) / tmax_days.sum(axis=0)
                - np.where(tmin_days > 0, tmin, 0).sum(axis=0) / tmin_days.sum(axis=0)
            ) / 10
        on = np.asarray(store.array_of(onset, "onset")[:, :, band])
        edge = np.asarray(store.array_of(onset, "edge")[:, :, band])
        usual = _days(np.asarray(store.array_of(calendar, "onset")[:, band]))
        sowing = _days(np.asarray(store.array_of(calendar, "sowing")[:, band]))
        cycle = _days(np.asarray(store.array_of(calendar, "cycle_days")[:, :, band]))
        heat_start = _days(np.asarray(store.array_of(calendar, "heat_start")[:, :, band]))
        heat_days = _days(np.asarray(store.array_of(calendar, "heat_days")[:, :, band]))
        classes = np.asarray(store.array_of(calendar, "cycle_class")[:, :, band])
        for s in range(2):
            flags = start_flags(
                on[:, s].reshape(years.size, cells),
                edge[:, s].reshape(years.size, cells),
                usual[s].ravel(),
            )
            targets["start_flag"][s, :, band] = flags.reshape(years.size, *shape)
            for c, method in enumerate(methods):
                args = (sowing[s].ravel(), cycle[c, s].ravel())
                heat_args = (heat_start[c, s].ravel(), heat_days[c, s].ravel())
                drought_row, heat_row = used[method.crop]["drought"], used[method.crop]["heat"]
                if drought_row is not None:
                    first, end = windows(drought_row, *args, *heat_args)
                    total = window_sums(rain_mm, rain_held, *window_dekads(first, end), year_starts)
                    targets["drought_rain"][c, s, :, band] = _scaled(total, 0.1).reshape(
                        years.size, *shape
                    )
                if heat_row is not None and heat_row.base_c is not None:
                    first, end = windows(heat_row, *args, *heat_args)
                    values, held = dd[heat_row.base_c]
                    total = window_sums(values, held, *window_dekads(first, end), year_starts)
                    targets["heat_degree_days"][c, s, :, band] = _scaled(total, 0.01).reshape(
                        years.size, *shape
                    )
                    layers = probability.validity_layers(
                        total,
                        np.isfinite(total),
                        ("year", "cell"),
                        commodity=method.crop,
                        hazard="heat",
                        table=table,
                        cycle_class=classes[c, s].ravel(),
                        class_names=method.classes if len(method.classes) > 1 else (),
                    )
                    beyond = np.asarray(layers["beyond_valid_range"].values, dtype=np.int8)
                    targets["heat_beyond_valid_range"][c, s, :, band] = beyond.reshape(
                        years.size, *shape
                    )
                    if s == 0:
                        flagged[method.crop][0] += int(
                            np.isin(beyond, (validity.ABOVE, validity.BELOW)).sum()
                        )
                        flagged[method.crop][1] += int((beyond >= 0).sum())
                else:
                    targets["heat_beyond_valid_range"][c, s, :, band] = np.full(
                        (years.size, *shape), validity.NOT_STATED, dtype=np.int8
                    )
        log.info("seasons: rows %d to %d done", band.start, band.stop)
    water = near_water(has_temperature, mean_range)
    targets["tmin_near_water"][:] = water
    store.finish(out / STORE)
    source = validity.snapshot_source()
    return {
        "loss_rows": {
            crop: {
                hazard: (
                    None
                    if row is None
                    else {
                        "form": row.form,
                        "base_c": row.base_c,
                        "window": _window_text(row),
                    }
                )
                for hazard, row in by.items()
            }
            for crop, by in used.items()
        },
        "first_season_heat_beyond_valid_range": {
            crop: {"seasons_beyond": n[0], "seasons_judged": n[1]}
            for crop, n in flagged.items()
            if n[1]
        },
        "cells_near_sea": int(((water & NEAR_SEA) > 0).sum()),
        "cells_narrow_range": int(((water & NARROW_RANGE) > 0).sum()),
        "cells_with_temperature": int(has_temperature.sum()),
        "evidence_commit": source.get("commit", ""),
        "evidence_snapshot_sha256": source.get("snapshot_sha256", ""),
        "methods_table_sha256": hashlib.sha256(methods_table_bytes()).hexdigest(),
        "seconds": round(time.monotonic() - started, 1),
    }
