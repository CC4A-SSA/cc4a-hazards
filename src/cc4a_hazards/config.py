"""Run settings: one YAML file per run, validated before any work starts."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from cc4a_hazards.grid import Grid

DATA_ROOT_ENV = "CC4A_HAZARDS_DATA"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BBox(_Model):
    """A bounding box in degrees."""

    west: float = Field(ge=-180, le=180)
    south: float = Field(ge=-90, le=90)
    east: float = Field(ge=-180, le=180)
    north: float = Field(ge=-90, le=90)

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if not (self.west < self.east and self.south < self.north):
            raise ValueError("bbox needs west < east and south < north")
        return self


class Source(_Model):
    """One daily variable in a Zarr store, pinned to one revision.

    Attributes
    ----------
    url
        The dataset's page on the Hugging Face Hub, or a local directory.
    revision
        Full commit hash of the dataset. A branch or tag name is rejected,
        because what it points at can change.
    store
        Path of the Zarr store inside the dataset.
    variable
        Name of the array to read.
    """

    url: str = Field(min_length=1)
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    store: str = Field(min_length=1)
    variable: str = Field(min_length=1)

    def location(self) -> str:
        """Return where the store is read from, with the revision in the address."""
        if self.url.startswith(("http://", "https://")):
            return f"{self.url.rstrip('/')}/resolve/{self.revision}/{self.store}"
        return str(Path(self.url) / self.store)


class Sources(_Model):
    """The daily sources a run reads."""

    rainfall: Source
    tmax: Source
    tmin: Source | None = None
    """Daily minimum temperature. Needed by ``acquire-tmin`` and every stage after it."""


class ZoneCountries(_Model):
    """The countries the ``zones`` stage keeps (decision 0029).

    Attributes
    ----------
    grid, sha256
        File name, under ``inputs/`` in the data root, of a NumPy ``.npz`` that
        ``scripts/zone_countries.py`` writes from FAO GAUL 2024: ``codes`` (a country index
        per 0.05 degree cell, 0 outside the countries kept), ``iso3`` (the country of each
        index, index 1 first), ``west``, ``north`` and ``res``; and its SHA-256.
    """

    grid: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class CycleZones(_Model):
    """The trial medians of cycle length by zone (decision 0028).

    The CC4A warmth bands since 16 Dec 2026, Köppen-Geiger before: any scheme whose
    zones are codes 1 to 255.

    Attributes
    ----------
    table, table_sha256
        File name, under ``inputs/`` in the data root, of the table of medians by crop
        and zone that ``scripts/cycle_zone_inputs.py`` writes, and its SHA-256.
    grid, grid_sha256
        File name of the zone of every 0.05 degree cell (a NumPy ``.npz``), and its
        SHA-256. Without them the zones are the CC4A warmth bands, worked out from the
        run's own dekadal cube (``cc4a_hazards.zones``), which then needs degree days
        above 0 degC.
    first_year, last_year
        The climate years of the warmth bands.
    """

    table: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    table_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    grid: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._-]+$")
    grid_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    first_year: int = Field(default=1991, ge=1981)
    last_year: int = 2020

    @model_validator(mode="after")
    def _paired(self) -> Self:
        if (self.grid is None) != (self.grid_sha256 is None):
            raise ValueError("cycle_zones: give grid and grid_sha256 together, or neither")
        if self.last_year < self.first_year:
            raise ValueError("cycle_zones: last_year is before first_year")
        return self


class RiceCalendar(_Model):
    """Rice calendars by sub-national unit from RiceAtlas (decision 0033).

    Attributes
    ----------
    units, sha256
        File name, under ``inputs/`` in the data root, of the ``.npz`` that
        ``scripts/riceatlas_units.py`` writes from RiceAtlas (Laborte et al. 2017):
        the unit holding each 0.05 degree cell's centre and each unit's calendar; and
        its SHA-256.
    match_days
        A RiceAtlas season sets the rice cycle of a cell's season only where its planting
        peak (the day it goes into the field) is within this many days of the cell's
        sowing (45).
    """

    units: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    match_days: int = Field(default=45, ge=0, le=182)


class CaneIrrigation(_Model):
    """The irrigated share of sugarcane (decisions 0014 and 0030).

    Attributes
    ----------
    share, share_sha256
        File name, under ``inputs/`` in the data root, of the ``.npz`` that
        ``scripts/cane_irrigated_share.py`` writes from MapSPAM 2020 (irrigated over all
        physical area), and its SHA-256.
    cut_off
        The share at or above which drought is not applied to cane (0.8, decision 0014).
    """

    share: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    share_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    cut_off: float = Field(default=0.8, gt=0, le=1)


class TmaxCorrection(_Model):
    """Where a correction of the temperature source comes from (decisions 0010, 0027).

    Used for the maximum (``tmax_correction``) and for the minimum
    (``tmin_correction``): each has its own station table.

    Attributes
    ----------
    stations
        File name of the station table, under ``inputs/`` in the data root. One
        row per station: its offset (``bias``, source less station, degC), its
        position and height, and the values describing its cell, as
        ``scripts/station_covariates.py`` writes them.
    sha256
        SHA-256 of that file. The stage refuses a table that does not match, so a
        changed table always gives a new stage key.
    first_year, last_year
        The years over which the values describing a cell are worked out. They
        must be the years the station table was made with.
    """

    stations: str = Field(pattern=r"^[A-Za-z0-9._-]+$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    first_year: int = Field(default=2015, ge=1981)
    last_year: int = 2024

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.last_year < self.first_year:
            raise ValueError("tmax_correction: last_year is before first_year")
        return self


class RunConfig(_Model):
    """Settings for one pipeline run.

    Machine-specific paths are not settings. The data root comes from the
    ``CC4A_HAZARDS_DATA`` environment variable, see :func:`data_root`.
    """

    name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    bbox: BBox
    resolution_deg: float = Field(default=0.05, gt=0)
    first_year: int = Field(ge=1981)
    last_year: int
    sources: Sources
    heat_thresholds_c: tuple[float, ...] = ()
    degree_day_bases_c: tuple[float, ...] = ()
    """Base temperatures for degree days (decision 0015). Degree days between two
    bases are the difference of the degree days above each."""
    tmax_correction: TmaxCorrection | None = None
    tmin_correction: TmaxCorrection | None = None
    cycle_zones: CycleZones | None = None
    """Trial medians of cycle length by zone for the fixed-days crops (decision 0028).
    Without it those crops keep the Concern sums or the default length."""
    rice_calendar: RiceCalendar | None = None
    """RiceAtlas calendars for the rice cycle (decision 0033). Without it rice keeps the
    trial medians of ``cycle_zones``, or the Concern sum."""
    cane_irrigation: CaneIrrigation | None = None
    """The irrigated share of sugarcane for the ``perennials`` stage (decision 0030).
    Without it cane drought is written for every cell and the share is unknown."""
    zone_countries: ZoneCountries | None = None
    """Countries the ``zones`` stage keeps (decision 0029). Without it every land cell of
    the box gets zones."""
    """The minimum's own correction (decision 0027). Without it ``dekads`` shifts the
    minimum by the maximum's offset, as decision 0015 had it."""
    tmax_offset_shift_se: float = Field(default=0.0, ge=-3, le=3)
    """Move the offset by this many of each cell's standard errors before it is subtracted,
    to see how much the result depends on the correction (decision 0010). 0 for results."""

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.last_year < self.first_year:
            raise ValueError("last_year is before first_year")
        if any(b <= a for a, b in itertools.pairwise(self.heat_thresholds_c)):
            raise ValueError("heat_thresholds_c must be strictly increasing")
        if any(abs(t * 10 - round(t * 10)) > 1e-6 for t in self.heat_thresholds_c):
            raise ValueError("heat_thresholds_c must be multiples of 0.1: the sources store tenths")
        bases = self.degree_day_bases_c
        if any(b <= a for a, b in itertools.pairwise(bases)):
            raise ValueError("degree_day_bases_c must be strictly increasing")
        if any(abs(b * 10 - round(b * 10)) > 1e-6 for b in bases):
            raise ValueError(
                "degree_day_bases_c must be multiples of 0.1: the sources store tenths"
            )
        if any(not 0 <= b <= 50 for b in bases):
            raise ValueError("degree_day_bases_c must lie between 0 and 50 degC")
        for name in ("tmax_correction", "tmin_correction"):
            fix = getattr(self, name)
            if fix and not (self.first_year <= fix.first_year and fix.last_year <= self.last_year):
                raise ValueError(
                    f"{name} years must lie within the run's years: the cell values "
                    "are worked out from the run's daily copy"
                )
        return self

    def grid(self) -> Grid:
        """Return the working grid that covers the run's bounding box."""
        b = self.bbox
        return Grid.from_bbox(b.west, b.south, b.east, b.north, self.resolution_deg)

    def heat_thresholds_tenths(self) -> tuple[int, ...]:
        """Return the temperature ladder in tenths of a degree, as the sources store it."""
        return tuple(round(t * 10) for t in self.heat_thresholds_c)

    def degree_day_bases_tenths(self) -> tuple[int, ...]:
        """Return the degree-day base temperatures in tenths of a degree."""
        return tuple(round(b * 10) for b in self.degree_day_bases_c)

    def settings_hash(self) -> str:
        """Return a SHA-256 of the whole settings file, stable across key order and machines.

        It identifies the file. What decides whether a stage is rebuilt is the
        stage key, see :func:`cc4a_hazards.stages.stage_key`.
        """
        blob = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()


def load_run(path: Path) -> RunConfig:
    """Read and validate a run settings file.

    Parameters
    ----------
    path
        A YAML file, see ``runs/``.

    Returns
    -------
    RunConfig
        The validated settings.

    Raises
    ------
    ValueError
        If the file is not a YAML mapping or fails validation.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: expected a YAML mapping at the top level")
    return RunConfig.model_validate(raw)


def data_root() -> Path:
    """Return the directory where this machine keeps pipeline data.

    Raises
    ------
    RuntimeError
        If ``CC4A_HAZARDS_DATA`` is not set.
    """
    value = os.environ.get(DATA_ROOT_ENV)
    if not value:
        raise RuntimeError(f"set the {DATA_ROOT_ENV} environment variable to the data directory")
    return Path(value)
