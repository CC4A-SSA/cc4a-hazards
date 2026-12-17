"""Write and open the pipeline's own Zarr stores.

Every store the pipeline writes has the same skeleton: a ``time`` axis in days
since 1980-01-01 (left out by a store that holds one value per cell), ``lat`` and
``lon`` cell centres with rows running north to
south, and a ``spatial_ref`` variable that names the coordinate system. The
attributes follow the CF conventions, so xarray, GDAL and QGIS read a store
without being told anything.
"""

from __future__ import annotations

import warnings
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import DTypeLike, NDArray
from zarr.codecs import BloscCodec, ZstdCodec
from zarr.core.metadata import ArrayV3Metadata
from zarr.errors import ZarrUserWarning
from zarr.types import ArrayV3

from cc4a_hazards.grid import Grid

EPOCH = np.datetime64("1980-01-01", "D")
TIME_UNITS = "days since 1980-01-01"
CONVENTIONS = "CF-1.10"
ZSTD_LEVEL = 5
_WGS84 = (
    'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],'
    'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4326"]]'
)

Attrs = Mapping[str, str | int | float | list[float]]


def create(
    path: Path,
    grid: Grid,
    dates: NDArray[np.datetime64] | None,
    attrs: Attrs,
    ends: NDArray[np.datetime64] | None = None,
) -> zarr.Group:
    """Create a store with its axes written and no data variables yet.

    Parameters
    ----------
    path
        Directory to create.
    grid
        The grid of the data.
    dates
        The day each step along ``time`` starts on. ``None`` for a store without
        a time axis, which holds one value per cell.
    attrs
        Attributes of the store as a whole, for example its title.
    ends
        The last day of each step, where a step is longer than a day. Written
        as ``time_bnds``, so a reader can tell how long each step is.

    Returns
    -------
    zarr.Group
        The open store.
    """
    group = zarr.create_group(path, zarr_format=3, attributes={"Conventions": CONVENTIONS, **attrs})
    if dates is not None:
        _time_axis(group, dates, ends)
    _axis(
        group,
        "lat",
        grid.lats(),
        {"units": "degrees_north", "standard_name": "latitude", "axis": "Y"},
    )
    _axis(
        group,
        "lon",
        grid.lons(),
        {"units": "degrees_east", "standard_name": "longitude", "axis": "X"},
    )
    group.create_array(
        "spatial_ref",
        shape=(),
        dtype="int32",
        fill_value=0,
        attributes={
            "grid_mapping_name": "latitude_longitude",
            "semi_major_axis": 6378137.0,
            "inverse_flattening": 298.257223563,
            "crs_wkt": _WGS84,
            "spatial_ref": _WGS84,
            "GeoTransform": f"{grid.west} {grid.res} 0 {grid.north} 0 {-grid.res}",
        },
    )
    return group


def _time_axis(
    group: zarr.Group, dates: NDArray[np.datetime64], ends: NDArray[np.datetime64] | None
) -> None:
    days = (dates.astype("datetime64[D]") - EPOCH).astype(np.int32)
    _axis(
        group,
        "time",
        days,
        {
            "units": TIME_UNITS,
            "calendar": "proleptic_gregorian",
            "standard_name": "time",
            "axis": "T",
            **({} if ends is None else {"bounds": "time_bnds"}),
        },
    )
    if ends is not None:
        after = (ends.astype("datetime64[D]") - EPOCH).astype(np.int32) + 1
        bounds = group.create_array(
            "time_bnds",
            shape=(days.size, 2),
            dtype="int32",
            chunks=(days.size, 2),
            dimension_names=("time", "nv"),
        )
        bounds[:] = np.stack([days, after], axis=1)


def _axis(group: zarr.Group, name: str, values: NDArray[np.generic], attrs: Attrs) -> None:
    array = group.create_array(
        name,
        shape=values.shape,
        dtype=values.dtype,
        chunks=values.shape,
        dimension_names=(name,),
        attributes=dict(attrs),
    )
    array[:] = values


def add_axis(group: zarr.Group, name: str, values: NDArray[np.generic], attrs: Attrs) -> None:
    """Add one more axis to a store, for example the temperature ladder."""
    _axis(group, name, values, attrs)


def add_variable(
    group: zarr.Group,
    name: str,
    dims: tuple[str, ...],
    dtype: DTypeLike,
    chunks: tuple[int, ...],
    fill: int | None,
    attrs: Attrs,
) -> ArrayV3:
    """Add an empty data variable to a store.

    Parameters
    ----------
    group
        The store.
    name
        Variable name.
    dims
        Names of its dimensions, each already an axis of the store.
    dtype
        Stored type.
    chunks
        Chunk shape, one value per dimension. Clipped to the variable's shape.
    fill
        The stored value that means no data. ``None`` for a variable that
        always has a value, such as a count of days with data.
    attrs
        Attributes: ``long_name``, ``units``, and ``scale_factor`` if the
        stored values are scaled.

    Returns
    -------
    zarr.Array
        The array, ready to be written region by region.
    """
    shape = tuple(int(array_of(group, dim).shape[0]) for dim in dims)
    created = group.create_array(
        name,
        shape=shape,
        dtype=dtype,
        chunks=tuple(min(c, s) for c, s in zip(chunks, shape, strict=True)),
        compressors=_compressor(np.dtype(dtype)),
        fill_value=0 if fill is None else fill,
        dimension_names=dims,
        attributes={
            **({} if fill is None else {"_FillValue": fill}),
            "grid_mapping": "spatial_ref",
            **attrs,
        },
    )
    return _version_3(created, name)


def _compressor(dtype: np.dtype[np.generic]) -> BloscCodec | ZstdCodec:
    """Return the compressor for a stored type.

    Whole numbers of two or four bytes compress better when their bytes are
    grouped first (byte shuffle): the high bytes of neighbouring values are
    nearly all the same. One-byte counts have nothing to group.
    """
    if dtype.itemsize > 1:
        return BloscCodec(
            cname="zstd", clevel=ZSTD_LEVEL, shuffle="shuffle", typesize=dtype.itemsize
        )
    return ZstdCodec(level=ZSTD_LEVEL)


def _version_3(array: object, name: str) -> ArrayV3:
    if not isinstance(array, zarr.Array) or not isinstance(array.metadata, ArrayV3Metadata):
        raise TypeError(f"'{name}' is not a Zarr version 3 array")
    return array


def array_of(group: zarr.Group, name: str) -> ArrayV3:
    """Return a named array of a store.

    Raises
    ------
    TypeError
        If the name is a group, or the array is not Zarr version 3.
    """
    return _version_3(group[name], name)


def dimension_names(array: ArrayV3) -> tuple[str | None, ...]:
    """Return the names of an array's dimensions, in order."""
    metadata = array.metadata
    if not isinstance(metadata, ArrayV3Metadata):  # pragma: no cover - guarded by array_of
        raise TypeError("not a Zarr version 3 array")
    return tuple(metadata.dimension_names or ())


def dates_of(group: zarr.Group) -> NDArray[np.datetime64]:
    """Return the day each step along a store's ``time`` axis starts on."""
    days = np.asarray(array_of(group, "time")[:])
    dates: NDArray[np.datetime64] = EPOCH + days.astype("timedelta64[D]")
    return dates


def finish(path: Path) -> None:
    """Gather a store's metadata into one object, so it opens with a single read."""
    with warnings.catch_warnings():
        # zarr warns that consolidated metadata is not yet in the version 3
        # specification. Readers that do not know it ignore it.
        warnings.simplefilter("ignore", category=ZarrUserWarning)
        zarr.consolidate_metadata(path)


def directory_bytes(path: Path) -> int:
    """Return the size on disk of everything under a directory."""
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
