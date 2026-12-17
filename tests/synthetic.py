"""Synthetic source stores, laid out like the pinned daily cubes.

No third-party data is kept in git, and tests do not use the network. A test
that needs a source builds one here: a small Zarr store of 16-bit tenths on a
regular grid, with a daily time axis counted from 1980.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray

REVISION = "0" * 40
RES = 0.5
NORTH, WEST = 5.0, 30.0
NROWS, NCOLS = 20, 20
FIRST_DAY = np.datetime64("2019-12-01", "D")
LAST_DAY = np.datetime64("2022-01-31", "D")
RAIN_FILL, TMAX_FILL = -9999, -32768
EPOCH = np.datetime64("1980-01-01", "D")


def days() -> NDArray[np.datetime64]:
    """Return every day the synthetic sources hold."""
    return np.arange(FIRST_DAY, LAST_DAY + np.timedelta64(1, "D"))


def ocean() -> NDArray[np.bool_]:
    """Return the cells without data: the south-east corner of the source grid."""
    mask = np.zeros((NROWS, NCOLS), dtype=bool)
    mask[12:, 14:] = True
    return mask


@dataclass
class SourceSpec:
    """One synthetic source store. Change a field to break it on purpose."""

    variable: str
    units: str
    fill: int
    values: NDArray[np.int16]
    dtype: str = "int16"
    scale_factor: float = 0.1
    dims: tuple[str, ...] = ("time", "lat", "lon")
    dates: NDArray[np.datetime64] = field(default_factory=days)
    time_units: str = "days since 1980-01-01"
    extra: dict[str, NDArray[np.int16]] = field(default_factory=dict)
    """More variables in the same store, as the temperature store holds ``Tmin``."""


def rainfall_values(seed: int = 1) -> NDArray[np.int16]:
    """Return daily rainfall in tenths of a millimetre: mostly dry, some wet days."""
    rng = np.random.default_rng(seed)
    shape = (days().size, NROWS, NCOLS)
    wet = rng.random(shape) < 0.3
    values = np.where(wet, rng.integers(1, 600, shape), 0).astype(np.int16)
    values[:, ocean()] = RAIN_FILL
    return values


def tmax_values(seed: int = 2) -> NDArray[np.int16]:
    """Return daily maximum temperature in tenths of a degree, 20 to 42 degC."""
    rng = np.random.default_rng(seed)
    values = rng.integers(200, 421, (days().size, NROWS, NCOLS)).astype(np.int16)
    values[:, ocean()] = TMAX_FILL
    return values


def tmin_values(seed: int = 3) -> NDArray[np.int16]:
    """Return daily minimum temperature in tenths: 5 to 15 degC below the maximum."""
    rng = np.random.default_rng(seed)
    values = tmax_values() - rng.integers(50, 151, (days().size, NROWS, NCOLS))
    values[:, ocean()] = TMAX_FILL
    return values.astype(np.int16)


def rainfall_spec() -> SourceSpec:
    """Return a well-formed rainfall source."""
    return SourceSpec("precip", "mm", RAIN_FILL, rainfall_values())


def tmax_spec() -> SourceSpec:
    """Return a well-formed temperature source."""
    return SourceSpec("Tmax", "degC", TMAX_FILL, tmax_values(), extra={"Tmin": tmin_values()})


def write_source(path: Path, spec: SourceSpec, array_fill: int | None = None) -> Path:
    """Write a synthetic source store and return its path.

    ``array_fill`` sets what the array fills a missing chunk with, when that is
    to differ from the no-data value.
    """
    group = zarr.create_group(
        path, zarr_format=3, overwrite=True, attributes={"last_updated": "2026-01-01"}
    )
    axes: dict[str, tuple[NDArray[np.generic], str]] = {
        "time": ((spec.dates - EPOCH).astype(np.int32), spec.time_units),
        "lat": (NORTH - RES * (np.arange(NROWS) + 0.5), "degrees_north"),
        "lon": (WEST + RES * (np.arange(NCOLS) + 0.5), "degrees_east"),
    }
    for name, (values, units) in axes.items():
        array = group.create_array(
            name,
            shape=values.shape,
            dtype=values.dtype,
            dimension_names=(name,),
            attributes={"units": units},
        )
        array[:] = values
    for name, values in {spec.variable: spec.values, **spec.extra}.items():
        data = group.create_array(
            name,
            shape=values.shape,
            dtype=spec.dtype,
            chunks=(128, 16, 16),
            fill_value=spec.fill if array_fill is None else array_fill,
            dimension_names=spec.dims,
            attributes={
                "units": spec.units,
                "scale_factor": spec.scale_factor,
                "add_offset": 0.0,
                "_FillValue": spec.fill,
            },
        )
        data[:] = values.astype(spec.dtype)
    return path


def relief(
    south: float, north: float, west: float, east: float, stride: int = 1
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Stand in for the relief model: ground rising to the north-west, sea east of 45 E.

    Pixels are those of the real model, one arc-minute apart, rows south to north.
    """
    step = 1 / 60
    rows = np.arange(np.floor((south + 90) / step), np.floor((north + 90) / step) + 1, stride)
    cols = np.arange(np.floor((west + 180) / step), np.floor((east + 180) / step) + 1, stride)
    lats = -90 + (rows + 0.5) * step
    lons = -180 + (cols + 0.5) * step
    heights = 1500 + 40 * lats[:, None] - 30 * (lons[None, :] - 35) + 0 * lons[None, :]
    heights = heights + 200 * np.sin(lats[:, None] * 7) * np.cos(lons[None, :] * 5)
    heights[:, lons > 45] = -50.0
    return heights.astype(np.float64), lats.astype(np.float64), lons.astype(np.float64)


def run_settings(hub: Path, **changes: object) -> dict[str, object]:
    """Return run settings that read the synthetic sources under ``hub``."""
    settings: dict[str, object] = {
        "name": "synthetic",
        "bbox": {"west": 33.0, "south": -3.0, "east": 39.0, "north": 2.0},
        "resolution_deg": RES,
        "first_year": 2020,
        "last_year": 2021,
        "sources": {
            "rainfall": {
                "url": str(hub),
                "revision": REVISION,
                "store": "rainfall.zarr",
                "variable": "precip",
            },
            "tmax": {
                "url": str(hub),
                "revision": REVISION,
                "store": "tmax.zarr",
                "variable": "Tmax",
            },
            "tmin": {
                "url": str(hub),
                "revision": REVISION,
                "store": "tmax.zarr",
                "variable": "Tmin",
            },
        },
        "heat_thresholds_c": [25, 30, 30.5, 35, 40],
        "degree_day_bases_c": [8, 30],
    }
    settings.update(changes)
    return settings
