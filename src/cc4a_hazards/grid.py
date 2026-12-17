"""Regular latitude-longitude grids and alignment checks."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

_DECIMALS = 9
_SNAP_DECIMALS = 6


@dataclass(frozen=True)
class Grid:
    """A regular grid in degrees, described by its outer edges.

    Rows run north to south, as in the CHIRPS v3 and CHIRTS-ERA5 cubes.

    Parameters
    ----------
    res
        Cell size in degrees.
    west
        Longitude of the western edge of the first column.
    north
        Latitude of the northern edge of the first row.
    ncols
        Number of columns.
    nrows
        Number of rows.
    """

    res: float
    west: float
    north: float
    ncols: int
    nrows: int

    def __post_init__(self) -> None:
        if self.res <= 0:
            raise ValueError(f"res must be positive, got {self.res}")
        if self.ncols < 1 or self.nrows < 1:
            raise ValueError(f"grid must have at least one cell, got {self.nrows} x {self.ncols}")

    @property
    def east(self) -> float:
        """Longitude of the eastern edge of the last column."""
        return round(self.west + self.ncols * self.res, _DECIMALS)

    @property
    def south(self) -> float:
        """Latitude of the southern edge of the last row."""
        return round(self.north - self.nrows * self.res, _DECIMALS)

    @property
    def shape(self) -> tuple[int, int]:
        """Array shape as ``(nrows, ncols)``."""
        return (self.nrows, self.ncols)

    def lons(self) -> NDArray[np.float64]:
        """Longitudes of the cell centres, west to east."""
        return np.round(self.west + self.res * (np.arange(self.ncols) + 0.5), _DECIMALS)

    def lats(self) -> NDArray[np.float64]:
        """Latitudes of the cell centres, north to south."""
        return np.round(self.north - self.res * (np.arange(self.nrows) + 0.5), _DECIMALS)

    @classmethod
    def from_bbox(
        cls,
        west: float,
        south: float,
        east: float,
        north: float,
        res: float,
        origin: tuple[float, float] = (-180.0, 90.0),
    ) -> Grid:
        """Build the smallest grid on a global lattice that covers a bounding box.

        The box is snapped outward to the lattice, so the grid never covers less
        than was asked for.

        Parameters
        ----------
        west, south, east, north
            Bounding box edges in degrees.
        res
            Cell size in degrees.
        origin
            ``(longitude, latitude)`` of the north-west corner of the lattice.
            The default is the lattice of the CHIRPS v3 and CHIRTS-ERA5 cubes.

        Returns
        -------
        Grid
            The covering grid.
        """
        if not (west < east and south < north):
            raise ValueError("bounding box needs west < east and south < north")
        ox, oy = origin
        col0 = math.floor(round((west - ox) / res, _SNAP_DECIMALS))
        col1 = math.ceil(round((east - ox) / res, _SNAP_DECIMALS))
        row0 = math.floor(round((oy - north) / res, _SNAP_DECIMALS))
        row1 = math.ceil(round((oy - south) / res, _SNAP_DECIMALS))
        return cls(
            res=res,
            west=round(ox + col0 * res, _DECIMALS),
            north=round(oy - row0 * res, _DECIMALS),
            ncols=col1 - col0,
            nrows=row1 - row0,
        )

    def is_aligned_with(self, other: Grid, tol: float = 1e-6) -> bool:
        """Report whether two grids share a cell size and a lattice.

        Parameters
        ----------
        other
            The grid to compare with.
        tol
            Tolerance, as a fraction of a cell.

        Returns
        -------
        bool
            True if cell edges of the two grids coincide where they overlap.
        """
        if abs(self.res - other.res) > tol * self.res:
            return False
        dx = (self.west - other.west) / self.res
        dy = (self.north - other.north) / self.res
        return abs(dx - round(dx)) < tol and abs(dy - round(dy)) < tol
