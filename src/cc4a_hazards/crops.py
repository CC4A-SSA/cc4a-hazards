"""Crop temperature requirements by growth stage.

The values are transcribed from the temperature figures of Concern Worldwide (2017),
*Crop weather and climate vulnerability profiles*. The report's terms allow personal and
non-commercial copying only, so the transcribed table is not in this repository: it is
read from the data root and checked against the SHA-256 below (see
``docs/data/crop-temperature-thresholds.md``). The table holds only what the figures
show. Anything computed from it, such as stage timing or heat thresholds, is computed
here so that it cannot drift from the source values.

Heat is not judged stage by stage. Each crop has one heat window: the reproductive stages
for grain, legume and oilseed crops, the whole season for root and tuber crops. Which
stages make up a crop's window is a judgement, recorded in decision 0007 and held in
``REPRODUCTIVE_STAGES`` and ``WHOLE_SEASON`` below, not in the table.
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cc4a_hazards.config import data_root

TABLE = "crop_temperature_concern2017.csv"
# The table this code was checked against (21 Nov 2026, scripts/verify_concern_table.py).
# Pinning it here keeps every stage key valid: the values cannot change without a code
# change, as when the table shipped with the package.
TABLE_SHA256 = "6c446c484a0ee2484efc7047c3d890db9513285ba954f5caf4b542c7d73573df"
TABLE_ENV = "CC4A_HAZARDS_CROP_TABLE"
SOURCE = (
    "Concern Worldwide (2017). Crop weather and climate vulnerability profiles. "
    "Dublin: Concern Worldwide."
)

# Decision 0007. First and last stage of the reproductive window, by ``stage_order``: from
# the stage in which the crop flowers (with the short stage just before it, where the
# report draws one) to the end of grain, pod or seed filling. A stage that is ripening or
# maturation alone is left out.
REPRODUCTIVE_STAGES: dict[str, tuple[int, int]] = {
    "maize": (3, 5),  # tasselling, flowering, kernel development
    "pearl_millet": (5, 6),  # flowering and seed formation, grain filling and ripening
    "sorghum": (5, 6),  # floral initiation and anthesis, blooming and soft dough
    "rice": (5, 7),  # heading, anthesis, grain filling and ripening
    "rice_indica": (4, 5),  # anthesis, grain filling
    "common_bean": (3, 4),  # flowering and pod setting, pod development and bean filling
    "cowpea": (4, 5),  # flowering, pod formation and maturation
    "groundnut": (4, 5),  # flowering and peg formation, pod formation and maturation
    "pigeon_pea": (4, 4),  # flowering, the last stage the report draws
    "soybean": (3, 4),  # flowering, pod development
    "bambara_groundnut": (3, 4),  # flowering, pod development
    "sunflower": (4, 5),  # first to last anthesis, embryo filling
}
# Decision 0007. Crops harvested for a root or tuber: heat is judged over every stage.
WHOLE_SEASON: frozenset[str] = frozenset({"cassava", "potato", "sweet_potato", "yam"})


class StageProfile(BaseModel):
    """Temperature requirements of one growth stage of one crop, as drawn in the report.

    Temperatures are in degrees Celsius. A value the figure does not show is ``None``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    crop: str = Field(pattern=r"^[a-z][a-z_]*$")
    mapspam_code: str | None = Field(default=None, pattern=r"^[a-z]{4}$")
    stage_order: int = Field(ge=1)
    stage: str = Field(min_length=1)
    duration_group: int | None = Field(default=None, ge=1)
    duration_min_days: int | None = Field(default=None, ge=0)
    duration_max_days: int | None = Field(default=None, ge=0)
    opt_day_low_c: float
    opt_day_high_c: float
    opt_night_low_c: float | None = None
    opt_night_high_c: float | None = None
    max_c: float | None = None
    max_night_c: float | None = None
    min_c: float | None = None
    min_night_c: float | None = None
    basis: Literal["air", "soil"]
    figure: int = Field(ge=1)
    page: int = Field(ge=1)
    note: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.opt_day_low_c > self.opt_day_high_c:
            raise ValueError("optimum day range is reversed")
        if (self.opt_night_low_c is None) != (self.opt_night_high_c is None):
            raise ValueError("optimum night range needs both ends or neither")
        if (
            self.opt_night_low_c is not None
            and self.opt_night_high_c is not None
            and self.opt_night_low_c > self.opt_night_high_c
        ):
            raise ValueError("optimum night range is reversed")
        if self.max_c is not None and self.max_c < self.opt_day_high_c:
            raise ValueError("maximum is below the optimum day range")
        if self.min_c is not None and self.min_c > self.opt_day_low_c:
            raise ValueError("minimum is above the optimum day range")
        if (self.duration_group is None) != (self.duration_min_days is None):
            raise ValueError("a duration needs a duration group, and a group needs a duration")
        if self.duration_max_days is not None and (
            self.duration_min_days is None or self.duration_max_days < self.duration_min_days
        ):
            raise ValueError("duration range is reversed or has no lower end")
        return self


@dataclass(frozen=True)
class StageWindow:
    """When a growth stage can fall, in days after sowing.

    Attributes
    ----------
    stage_order
        Position of the stage in the crop's sequence, from 1.
    start_min, start_max
        Earliest and latest day the stage can start.
    end_min
        Earliest day the stage can end.
    end_max
        Latest day the stage can end, or ``None`` when the report gives no upper limit.
    """

    stage_order: int
    start_min: int
    start_max: int
    end_min: int
    end_max: int | None


@dataclass(frozen=True)
class HeatThresholds:
    """Daily maximum temperatures that bound the heat tiers of a stage or a heat window.

    ``severe`` and ``extreme`` are ``None`` when the report gives no ceiling.
    """

    moderate: float
    severe: float | None
    extreme: float | None


@dataclass(frozen=True)
class HeatWindow:
    """The part of a crop's season in which heat is judged (decision 0007).

    Attributes
    ----------
    crop
        Crop name.
    kind
        ``reproductive`` for flowering to the end of grain, pod or seed filling;
        ``season`` for every stage.
    first_stage, last_stage
        The stages the window runs from and to, by ``stage_order``.
    start_min, start_max
        Earliest and latest day after sowing the window can start. ``None`` when the
        report gives no durations for the crop.
    days_min
        Shortest length of the window in days. ``None`` when the report gives no durations.
    days_max
        Longest length of the window, or ``None`` when the report gives no durations or no
        upper limit for the last stage.
    """

    crop: str
    kind: Literal["reproductive", "season"]
    first_stage: int
    last_stage: int
    start_min: int | None
    start_max: int | None
    days_min: int | None
    days_max: int | None


def _parse(row: dict[str, str]) -> StageProfile:
    return StageProfile.model_validate({key: value for key, value in row.items() if value})


def _check_crop(crop: str, stages: tuple[StageProfile, ...]) -> None:
    if [s.stage_order for s in stages] != list(range(1, len(stages) + 1)):
        raise ValueError(f"{crop}: stage_order must run 1, 2, 3 ... without gaps")
    if len({(s.mapspam_code, s.figure, s.page) for s in stages}) != 1:
        raise ValueError(f"{crop}: MapSPAM code, figure and page must be the same on every row")
    groups = [s.duration_group for s in stages]
    if any(g is None for g in groups):
        if any(g is not None for g in groups):
            raise ValueError(f"{crop}: durations must be given for every stage or for none")
        return
    numbers = [g for g, _ in itertools.groupby(groups)]
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError(f"{crop}: duration_group must run 1, 2, 3 ... in stage order")
    for number, members in itertools.groupby(stages, key=lambda s: s.duration_group):
        if len({(s.duration_min_days, s.duration_max_days) for s in members}) != 1:
            raise ValueError(f"{crop}: stages in duration group {number} must share one duration")
    if any(s.duration_max_days is None for s in stages if s.duration_group != numbers[-1]):
        raise ValueError(f"{crop}: only the last duration may be open-ended")


def table_path() -> Path:
    """Return where the crop temperature table is read from.

    ``CC4A_HAZARDS_CROP_TABLE`` if set, otherwise ``reference/`` in the data root.
    """
    value = os.environ.get(TABLE_ENV)
    if value:
        return Path(value)
    return data_root() / "reference" / TABLE


@cache
def load_temperature_profiles() -> dict[str, tuple[StageProfile, ...]]:
    """Read the crop temperature table from the data root.

    Returns
    -------
    dict
        Growth stages in order, keyed by crop name.

    Raises
    ------
    FileNotFoundError
        If the table is not where :func:`table_path` says.
    ValueError
        If the file is not the pinned table, or a row, or the sequence of rows for a
        crop, is inconsistent.
    """
    path = table_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"{path}: the crop temperature table of Concern Worldwide (2017) is not in this "
            "repository; transcribe it as docs/data/crop-temperature-thresholds.md says, or "
            f"point {TABLE_ENV} at a copy"
        )
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != TABLE_SHA256:
        raise ValueError(
            f"{path}: SHA-256 {digest} is not the checked table ({TABLE_SHA256}); "
            "a changed table needs a code change, so that stage keys change with it"
        )
    rows = [_parse(row) for row in csv.DictReader(io.StringIO(raw.decode("utf-8")))]
    table: dict[str, tuple[StageProfile, ...]] = {}
    for crop, members in itertools.groupby(rows, key=lambda r: r.crop):
        if crop in table:
            raise ValueError(f"{crop}: rows are not together in the table")
        stages = tuple(members)
        _check_crop(crop, stages)
        table[crop] = stages
    return table


def stages_of(crop: str) -> tuple[StageProfile, ...]:
    """Return the growth stages of one crop, in order.

    Raises
    ------
    KeyError
        If the crop is not in the table. The message lists the crops that are.
    """
    table = load_temperature_profiles()
    if crop not in table:
        raise KeyError(f"unknown crop '{crop}'; known crops: {', '.join(table)}")
    return table[crop]


def stage_windows(crop: str) -> tuple[StageWindow, ...] | None:
    """Work out when each stage can fall, from the stage durations.

    A stage can start no earlier than the shortest durations before it add up to, and no
    later than the longest. Where the report gives one duration across two stages, both
    stages get the window of the pair, because the report does not split it.

    Returns
    -------
    tuple of StageWindow or None
        One window per stage, or ``None`` when the report gives no durations for the crop.
    """
    stages = stages_of(crop)
    if stages[0].duration_group is None:
        return None
    windows: list[StageWindow] = []
    start_min = start_max = 0
    for _, members in itertools.groupby(stages, key=lambda s: s.duration_group):
        group = tuple(members)
        shortest, longest = group[0].duration_min_days, group[0].duration_max_days
        if shortest is None:  # pragma: no cover - excluded by StageProfile validation
            raise ValueError(f"{crop}: duration group without a duration")
        end_min = start_min + shortest
        end_max = None if longest is None else start_max + longest
        windows.extend(
            StageWindow(s.stage_order, start_min, start_max, end_min, end_max) for s in group
        )
        start_min, start_max = end_min, end_max if end_max is not None else start_max
    return tuple(windows)


def _bands(stages: tuple[StageProfile, ...], severe_fraction: float) -> HeatThresholds | None:
    if not 0 <= severe_fraction <= 1:
        raise ValueError("severe_fraction must be between 0 and 1")
    air = [s for s in stages if s.basis == "air"]
    if not air:
        return None
    moderate = min(s.opt_day_high_c for s in air)
    ceilings = [s.max_c for s in air if s.max_c is not None]
    if not ceilings:
        return HeatThresholds(moderate, None, None)
    extreme = min(ceilings)
    return HeatThresholds(moderate, moderate + severe_fraction * (extreme - moderate), extreme)


def heat_thresholds(stage: StageProfile, severe_fraction: float = 0.5) -> HeatThresholds | None:
    """Turn one stage's optimum and ceiling into the three heat thresholds.

    Follows decision 0006: moderate starts at the upper end of the optimum day range,
    extreme at the ceiling, and severe at a point between the two. Seasons are classified
    on a crop's heat window, not on single stages: see ``window_thresholds``.

    Parameters
    ----------
    stage
        The stage to convert.
    severe_fraction
        Where the severe threshold sits between the moderate and extreme thresholds,
        from 0 (at moderate) to 1 (at extreme). The default of 0.5 is a starting
        proposal, not an agreed value.

    Returns
    -------
    HeatThresholds or None
        ``None`` when the stage's values are soil temperatures, which a daily maximum
        air temperature cannot be compared with.
    """
    return _bands((stage,), severe_fraction)


def heat_window(crop: str) -> HeatWindow:
    """Return the part of the season in which heat is judged for one crop.

    Follows decision 0007. Timing comes from the stage durations. A duration that the
    report gives across two stages is counted whole.

    Raises
    ------
    KeyError
        If the crop is not in the table.
    ValueError
        If the crop is in the table but has not been given a heat window.
    """
    stages = stages_of(crop)
    kind: Literal["reproductive", "season"]
    if crop in REPRODUCTIVE_STAGES:
        kind, (first, last) = "reproductive", REPRODUCTIVE_STAGES[crop]
    elif crop in WHOLE_SEASON:
        kind, first, last = "season", 1, len(stages)
    else:
        raise ValueError(f"{crop}: no heat window assigned; see decision 0007")
    windows = stage_windows(crop)
    if windows is None:
        return HeatWindow(crop, kind, first, last, None, None, None, None)
    start, end = windows[first - 1], windows[last - 1]
    days_max = None if end.end_max is None else end.end_max - start.start_max
    return HeatWindow(
        crop,
        kind,
        first,
        last,
        start.start_min,
        start.start_max,
        end.end_min - start.start_min,
        days_max,
    )


def window_thresholds(crop: str, severe_fraction: float = 0.5) -> HeatThresholds | None:
    """Give the three heat thresholds of a crop's heat window.

    Follows decision 0007. The pipeline cannot tell which stage of the window a hot day
    falls in, so a day counts when it is too hot for any of them: moderate starts at the
    lowest optimum upper end among the window's stages, extreme at the lowest ceiling
    among them, and severe at a point between the two. Stages given as soil temperature
    are left out.

    Parameters
    ----------
    crop
        Crop name.
    severe_fraction
        Where the severe threshold sits between the moderate and extreme thresholds,
        from 0 (at moderate) to 1 (at extreme). The default of 0.5 is a starting
        proposal, not an agreed value.

    Returns
    -------
    HeatThresholds or None
        ``None`` when no stage in the window has air-temperature values. ``severe`` and
        ``extreme`` are ``None`` when no stage in the window has a ceiling.
    """
    window = heat_window(crop)
    return _bands(stages_of(crop)[window.first_stage - 1 : window.last_stage], severe_fraction)
