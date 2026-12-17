"""Flag seasons whose hazard falls outside a loss function's range of validity.

Each loss function in the CC4A evidence tables (``tables/loss_functions.csv`` of the
cc4a-evidence repository) may state the range of its metric over which it holds. A season
whose metric falls outside that range keeps its loss estimate, but at low confidence
(decision 0022). This module reads the range and marks the seasons; it does not compute
losses.

The range is compared with the row's own metric, in the row's own units (for groundnut
heat: sine degree days above 30 °C over the calendar season), never with the percentage
loss, which depends on which parameter (low, central or high) is used.

The ranges come from a snapshot of the evidence table shipped with the package
(``data/loss_validity.csv``), made by :func:`write_snapshot` from one named commit. The
snapshot's source, commit and checksums sit beside it in ``data/loss_validity.json``.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Final

import numpy as np
from numpy.typing import NDArray

TABLE: Final = "data/loss_validity.csv"
SOURCE: Final = "data/loss_validity.json"
EVIDENCE_PATH: Final = "tables/loss_functions.csv"

KEY_COLUMNS: Final = ("commodity", "hazard")
RANGE_COLUMNS: Final = ("valid_metric_min", "valid_metric_max", "valid_cycle_class", "valid_basis")
CONTEXT_COLUMNS: Final = ("form", "metric", "metric_base_c", "confidence", "status")
COLUMNS: Final = KEY_COLUMNS + CONTEXT_COLUMNS + RANGE_COLUMNS
YEAR_DAYS: Final = 365
WINDOW_COLUMNS: Final = (
    "window_start_frac",
    "window_end_frac",
    "window_start_days",
    "window_length_days",
)
"""Optional: the share of the calendar cycle a row's metric is summed over (decision 0026).
Kept in the snapshot when the evidence table has them."""
COMPUTED_FORMS: Final = {
    "drought": ("ky_shortfall",),
    "heat": ("exp_dd", "exp_dd_two_slope"),
}
"""The forms of loss row whose metric the ``seasons`` stage computes, by hazard. The
two-slope heat form reads the same metric as ``exp_dd``; only its loss differs."""

ALL_CLASSES: Final = "all"
"""Cycle class of a range that holds for every maturity class of the crop."""

WITHIN: Final = 0
ABOVE: Final = 1
BELOW: Final = 2
NOT_STATED: Final = 3
NO_SEASON: Final = -1
AttrValue = str | int | float | list[float]
"""A value :mod:`cc4a_hazards.store` can write as an attribute."""

FLAG_NAMES: Final = ("within", "above_maximum", "below_minimum", "range_not_stated")
"""Meaning of flags 0 to 3. Flag -1 marks a cell and year with no season."""


@dataclass(frozen=True)
class ValidRange:
    """Range of validity of one loss function, for one cycle class.

    Attributes
    ----------
    commodity, hazard
        The loss function's row, as named in the evidence table.
    cycle_class
        Maturity class the range is for, or ``"all"``.
    low, high
        Lowest and highest metric value the function holds for, in the metric's own
        units. ``None`` where the table states no limit on that side.
    basis
        How the limit was set, in one line.
    """

    commodity: str
    hazard: str
    cycle_class: str
    low: float | None
    high: float | None
    basis: str

    @property
    def stated(self) -> bool:
        """Whether the table gives a limit on either side."""
        return self.low is not None or self.high is not None


def _number(text: str, where: str) -> float | None:
    if not text.strip():
        return None
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{where}: '{text}' is not a number") from None
    if not np.isfinite(value):
        raise ValueError(f"{where}: '{text}' is not a finite number")
    return value


def parse_table(text: str) -> tuple[ValidRange, ...]:
    """Read ranges of validity from the text of a loss-function table.

    Rows with no limit are kept: they say that the function exists but states no range.

    Raises
    ------
    ValueError
        If a column is missing, a limit is not a number, the minimum is above the
        maximum, a row with a limit names no cycle class, or the same commodity, hazard
        and cycle class appear twice.
    """
    reader = csv.DictReader(text.splitlines())
    missing = [c for c in KEY_COLUMNS + RANGE_COLUMNS if c not in (reader.fieldnames or ())]
    if missing:
        raise ValueError(f"loss-function table lacks column(s): {', '.join(missing)}")
    ranges: list[ValidRange] = []
    seen: set[tuple[str, str, str]] = set()
    for row in reader:
        where = f"{row['commodity']} {row['hazard']}"
        low = _number(row["valid_metric_min"], f"{where} valid_metric_min")
        high = _number(row["valid_metric_max"], f"{where} valid_metric_max")
        if low is not None and high is not None and low > high:
            raise ValueError(f"{where}: valid_metric_min is above valid_metric_max")
        cycle_class = row["valid_cycle_class"].strip()
        if not cycle_class:
            if low is not None or high is not None:
                raise ValueError(f"{where}: a range needs valid_cycle_class ('all' or a class)")
            cycle_class = ALL_CLASSES
        key = (row["commodity"], row["hazard"], cycle_class)
        if key in seen:
            raise ValueError(f"{where} {cycle_class}: appears twice")
        seen.add(key)
        ranges.append(
            ValidRange(*key, low=low, high=high, basis=row["valid_basis"].strip()),
        )
    return tuple(ranges)


@cache
def load_table() -> tuple[ValidRange, ...]:
    """Read the ranges of validity from the snapshot shipped with the package.

    Raises
    ------
    FileNotFoundError
        If no snapshot has been made yet.
    """
    path = resources.files("cc4a_hazards").joinpath(TABLE)
    if not path.is_file():
        raise FileNotFoundError(
            f"no snapshot of the loss-function ranges at {TABLE}: make one with "
            "scripts/snapshot_loss_validity.py from a commit of cc4a-evidence"
        )
    return parse_table(path.read_text(encoding="utf-8"))


def snapshot_source() -> dict[str, str]:
    """Return where the shipped snapshot came from: repository, path, commit and checksums."""
    text = resources.files("cc4a_hazards").joinpath(SOURCE).read_text(encoding="utf-8")
    source: dict[str, str] = json.loads(text)
    return source


def range_for(
    table: Sequence[ValidRange], commodity: str, hazard: str, cycle_class: str = ALL_CLASSES
) -> ValidRange | None:
    """Return the range for a loss function and cycle class.

    The class's own range is used where the table has one, then the range for all
    classes. ``None`` where the table has no row for the function at all.

    The commodity is the loss function's row as chosen by the caller (a crop's own row,
    or ``general`` where the crop has none); this module does not choose it.
    """
    rows = [r for r in table if r.commodity == commodity and r.hazard == hazard]
    for wanted in (cycle_class, ALL_CLASSES):
        for row in rows:
            if row.cycle_class == wanted:
                return row
    return None


def flag(
    metric: NDArray[np.floating], held: NDArray[np.bool_], valid: ValidRange | None
) -> NDArray[np.int8]:
    """Mark each season as within, above or below the range, or as having none stated.

    Parameters
    ----------
    metric
        The season's metric, in the loss function's units. Any shape.
    held
        Where a season took place, broadcastable to ``metric``. Elsewhere the flag is
        ``NO_SEASON``, as it is where the metric has no value.
    valid
        The range, or ``None`` where the table has no row for the function.

    Returns
    -------
    numpy.ndarray
        ``int8`` flags of the shape of ``metric``: ``WITHIN``, ``ABOVE``, ``BELOW``,
        ``NOT_STATED`` or ``NO_SEASON``. A season on a limit is within the range.
    """
    values = np.asarray(metric, dtype=np.float64)
    out = np.full(values.shape, NOT_STATED, dtype=np.int8)
    if valid is not None and valid.stated:
        out[:] = WITHIN
        if valid.high is not None:
            out[values > valid.high] = ABOVE
        if valid.low is not None:
            out[values < valid.low] = BELOW
    out[~np.broadcast_to(held, values.shape) | np.isnan(values)] = NO_SEASON
    return out


def flag_by_class(
    metric: NDArray[np.floating],
    held: NDArray[np.bool_],
    cycle_class: NDArray[np.integer],
    class_names: Sequence[str],
    table: Sequence[ValidRange],
    commodity: str,
    hazard: str,
) -> NDArray[np.int8]:
    """Flag seasons where the range depends on each cell's maturity class.

    Parameters
    ----------
    cycle_class
        Class number per cell, as the calendar stores it: 0 for no class, ``k`` for the
        ``k``-th of ``class_names``. Broadcastable to ``metric``.
    class_names
        The crop's maturity classes from the shortest to the longest.

    Other parameters are as for :func:`flag`.

    Raises
    ------
    ValueError
        If a cell's class number is above the number of classes.
    """
    values = np.asarray(metric, dtype=np.float64)
    classes = np.broadcast_to(cycle_class, values.shape)
    if classes.size and int(classes.max()) > len(class_names):
        raise ValueError(f"class number {int(classes.max())} but only {len(class_names)} classes")
    names = (ALL_CLASSES, *class_names)
    out = np.full(values.shape, NO_SEASON, dtype=np.int8)
    for number, name in enumerate(names):
        here = classes == number
        if here.any():
            flags = flag(values, held, range_for(table, commodity, hazard, name))
            out[here] = flags[here]
    return out


def share_beyond(flags: NDArray[np.int8], axis: int = 0) -> NDArray[np.float32]:
    """Share of a cell's seasons that fall outside the range, along ``axis`` (the years).

    Only seasons with a stated range count. ``NaN`` where no season has one.
    """
    beyond = np.isin(flags, (ABOVE, BELOW)).sum(axis=axis)
    counted = np.isin(flags, (WITHIN, ABOVE, BELOW)).sum(axis=axis)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where(counted > 0, beyond / counted, np.nan)
    return share.astype(np.float32)


def flag_attrs(valid: ValidRange | None) -> dict[str, AttrValue]:
    """CF-style attributes of the flag variable, naming the range it was judged against."""
    attrs: dict[str, AttrValue] = {
        "long_name": "Season's metric against the loss function's range of validity",
        "units": "1",
        "flag_values": [NO_SEASON, *range(len(FLAG_NAMES))],
        "flag_meanings": "no_season " + " ".join(FLAG_NAMES),
        "comment": "Seasons outside the range keep their loss estimate at low confidence "
        "(decision 0022).",
    }
    if valid is not None:
        attrs |= {
            "valid_commodity": valid.commodity,
            "valid_hazard": valid.hazard,
            "valid_cycle_class": valid.cycle_class,
            "valid_metric_min": "" if valid.low is None else valid.low,
            "valid_metric_max": "" if valid.high is None else valid.high,
            "valid_basis": valid.basis,
        }
    return attrs


@dataclass(frozen=True)
class LossRow:
    """What the ``seasons`` stage needs of one loss function.

    Attributes
    ----------
    commodity, hazard, form
        The row and its functional form, as in the evidence table.
    base_c
        ``metric_base_c``: the base of the degree days, or ``None``.
    window
        Start and end of the metric's window as shares of the calendar cycle, or
        ``None`` where the table gives none.
    day_window
        First day of the window after sowing and its length in days, or ``None``.
        The window ends at the earlier of its last day and the end of the calendar
        cycle (decision 0031). A row gives shares or days, never both.
    """

    commodity: str
    hazard: str
    form: str
    base_c: float | None
    window: tuple[float, float] | None
    day_window: tuple[float, float] | None = None

    @property
    def computed(self) -> bool:
        """Whether the ``seasons`` stage computes this row's metric."""
        return self.form in COMPUTED_FORMS.get(self.hazard, ())


def parse_rows(text: str) -> tuple[LossRow, ...]:
    """Read the loss rows of a snapshot or evidence table, with their bases and windows.

    Raises
    ------
    ValueError
        If a base or a window share is not a number, a window has one end only, or its
        shares are not ``0 <= start < end <= 1``; if a day window has one value only, a
        negative start, a length outside 1 to 365 days or a part day; or if a row gives
        both.
    """
    rows: list[LossRow] = []
    for row in csv.DictReader(text.splitlines()):
        where = f"{row['commodity']} {row['hazard']}"
        base = _number(row.get("metric_base_c") or "", f"{where} metric_base_c")
        start = _number(row.get("window_start_frac") or "", f"{where} window_start_frac")
        end = _number(row.get("window_end_frac") or "", f"{where} window_end_frac")
        window: tuple[float, float] | None = None
        if (start is None) != (end is None):
            raise ValueError(f"{where}: a window needs both window_start_frac and window_end_frac")
        if start is not None and end is not None:
            if not 0 <= start < end <= 1:
                raise ValueError(f"{where}: window shares must satisfy 0 <= start < end <= 1")
            window = (start, end)
        first = _number(row.get("window_start_days") or "", f"{where} window_start_days")
        length = _number(row.get("window_length_days") or "", f"{where} window_length_days")
        days: tuple[float, float] | None = None
        if (first is None) != (length is None):
            raise ValueError(
                f"{where}: a day window needs both window_start_days and window_length_days"
            )
        if first is not None and length is not None:
            if first < 0 or not 0 < length <= YEAR_DAYS:
                raise ValueError(
                    f"{where}: a day window needs start >= 0 and 0 < length <= {YEAR_DAYS}"
                )
            if not (first.is_integer() and length.is_integer()):
                raise ValueError(f"{where}: a day window is in whole days")
            if window is not None:
                raise ValueError(f"{where}: a row gives window shares or days, not both")
            days = (first, length)
        rows.append(
            LossRow(row["commodity"], row["hazard"], row.get("form", ""), base, window, days)
        )
    return tuple(rows)


@cache
def load_rows() -> tuple[LossRow, ...]:
    """Read the loss rows from the snapshot shipped with the package."""
    load_table()  # the same checks, and the same message when there is no snapshot
    text = resources.files("cc4a_hazards").joinpath(TABLE).read_text(encoding="utf-8")
    return parse_rows(text)


def row_for(rows: Sequence[LossRow], commodity: str, hazard: str) -> LossRow | None:
    """Return a crop's own row for a hazard where its metric is computed, else ``None``."""
    for row in rows:
        if row.commodity == commodity and row.hazard == hazard:
            return row if row.computed else None
    return None


def _check_shape(text: str) -> None:
    """Refuse a table whose rows do not have as many fields as its header.

    A quote left undoubled inside a quoted field splits it, and a reader that maps
    fields to columns would then file the rest of the row under no column at all.
    """
    rows = list(csv.reader(text.splitlines()))
    width = len(rows[0]) if rows else 0
    for number, row in enumerate(rows[1:], start=2):
        if row and len(row) != width:
            raise ValueError(
                f"loss-function table, line {number} ({', '.join(row[:2])}): {len(row)} "
                f"fields where the header has {width}; a quote inside a field is probably "
                "not doubled"
            )


def write_snapshot(
    text: str, out_dir: Path, *, repository: str, commit: str, path: str = EVIDENCE_PATH
) -> Path:
    """Write the range columns of a loss-function table, and where they came from.

    Parameters
    ----------
    text
        The table as read from ``path`` at ``commit``.
    out_dir
        Folder for ``loss_validity.csv`` and ``loss_validity.json``.
    repository, commit, path
        Where the table came from, recorded in the JSON file.

    Returns
    -------
    pathlib.Path
        The CSV file written.

    Raises
    ------
    ValueError
        If the table fails :func:`parse_table` or lacks a column the snapshot keeps.
    """
    _check_shape(text)
    parse_table(text)
    reader = csv.DictReader(text.splitlines())
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or ())]
    if missing:
        raise ValueError(f"loss-function table lacks column(s): {', '.join(missing)}")
    parse_rows(text)
    kept = COLUMNS + tuple(c for c in WINDOW_COLUMNS if c in (reader.fieldnames or ()))
    out_dir.mkdir(parents=True, exist_ok=True)
    table = out_dir / Path(TABLE).name
    with table.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=kept, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(reader)
    source = {
        "repository": repository,
        "path": path,
        "commit": commit,
        "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "snapshot_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
        "made_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (out_dir / Path(SOURCE).name).write_text(json.dumps(source, indent=2) + "\n", "utf-8")
    return table
