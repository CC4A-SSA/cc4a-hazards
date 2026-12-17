"""Stages ``acquire`` and ``acquire-tmin``: copy the pinned daily cubes for the run's box.

The output of ``acquire`` is ``daily.zarr``: daily rainfall and maximum
temperature for the run's box and years, stored as the sources store them
(16-bit tenths). Every later stage reads this copy, so the remote sources are
read once per run.

``acquire-tmin`` does the same for daily minimum temperature, into
``tmin.zarr``. It is a stage of its own so that the daily copies made before
minimum temperature was needed, and everything built on them, stay valid
(decision 0015).

The checks stop the run when the data cannot be trusted. Nothing is written to
the final location in that case. What they found is kept in the provenance
record of the output.

A build that is interrupted (a dropped connection, a rate limit, a stopped
process) carries on where it left off: the blocks already copied are read back
from disk and checked again, and only the rest is fetched.
"""

from __future__ import annotations

import itertools
import json
import logging
import shutil
import time
from collections import deque
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue

from cc4a_hazards import store
from cc4a_hazards.config import RunConfig
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.runner import scratch_file
from cc4a_hazards.sources import (
    DailyCube,
    Throttle,
    box_slices,
    day_slice,
    is_remote,
    open_daily,
    read_block,
)

log = logging.getLogger(__name__)

STORE = "daily.zarr"
TMIN_STORE = "tmin.zarr"
PROGRESS = "progress.json"
"""Name of the scratch file that records the blocks copied so far. It sits beside
the build directory and is removed by the runner once the output is complete."""
CHUNKS = (128, 256, 256)
WORKERS = 4
MAX_REPAIRED_SHARE = 1e-5
"""Largest share of land cell-days that may be repaired before the run stops."""
MAX_ABOVE_CAP_IN_BLOCK = 1e-3
"""Largest share of a block's values that may be above the cap. More than this is
not a few bad pixels: the whole variable is in the wrong unit or scale."""
MAX_MASK_MISMATCH = 0.02
"""Largest share of cells that may hold data in one source and not the other."""


@dataclass(frozen=True)
class VariableSpec:
    """What a daily variable must look like.

    Parameters
    ----------
    units
        Units of the decoded values.
    long_name
        Description written into the store.
    low, high
        Plausible range in stored units (tenths). A value outside stops the run:
        it means a unit or scale error.
    cap
        Values above this are not physical and are repaired, see
        :func:`repair_above`. ``None`` for no repair.
    """

    units: str
    long_name: str
    low: int
    high: int
    cap: int | None = None


SPECS: Mapping[str, VariableSpec] = {
    # CHIRPS v3 holds real daily totals above 600 mm (tropical cyclones), so the
    # ceiling is 1,500 mm: high enough for those, low enough to catch a tenfold error.
    "rainfall": VariableSpec("mm", "Daily rainfall", low=0, high=15000),
    # CHIRTS-ERA5 carries a few impossible pixels (above 90 degC in places). The
    # world record is 56.7 degC, so anything above 57 degC is repaired and counted.
    "tmax": VariableSpec("degC", "Daily maximum 2 m air temperature", low=-250, high=620, cap=570),
    # The same store as tmax, so the same impossible pixels are repaired. Nights are
    # colder than days: the floor is -40 degC.
    "tmin": VariableSpec("degC", "Daily minimum 2 m air temperature", low=-400, high=620, cap=570),
}


def repair_above(
    block: NDArray[np.int16], valid: NDArray[np.bool_], cap: int
) -> tuple[NDArray[np.int16], NDArray[np.int64]]:
    """Replace values above a cap by the median of their valid neighbours.

    A value above the cap is replaced by the median of the cells in the 5 x 5
    window around it, on the same day, that hold data and are not themselves
    above the cap. With no such neighbour it is set to the cap.

    Parameters
    ----------
    block
        Stored values, ``(day, row, column)``.
    valid
        True where a cell holds data, ``(row, column)``.
    cap
        The largest physical value, in stored units.

    Returns
    -------
    tuple
        The repaired block (a copy if anything changed) and the number of
        cells repaired on each day.
    """
    bad = (block > cap) & valid
    counts = bad.sum(axis=(1, 2), dtype=np.int64)
    if not counts.any():
        return block, counts
    out = block.copy()
    usable = valid & ~bad
    for day, row, col in np.argwhere(bad):
        rows = slice(max(row - 2, 0), row + 3)
        cols = slice(max(col - 2, 0), col + 3)
        around = block[day, rows, cols][usable[day, rows, cols]]
        out[day, row, col] = int(np.median(around)) if around.size else cap
    return out, counts


def check_block(
    role: str,
    block: NDArray[np.int16],
    fill: int,
    dates: NDArray[np.datetime64],
    reference: NDArray[np.bool_] | None,
) -> NDArray[np.bool_]:
    """Check one block of days and return its no-data mask.

    Parameters
    ----------
    role
        ``"rainfall"``, ``"tmax"`` or ``"tmin"``.
    block
        Stored values, ``(day, row, column)``, after any repair.
    fill
        The stored value that means no data.
    dates
        The day of each step of the block.
    reference
        The mask of cells that hold data, from the first block. ``None`` for
        the first block.

    Returns
    -------
    numpy.ndarray
        True where a cell holds data, ``(row, column)``.

    Raises
    ------
    CheckFailedError
        If a day has no data at all, if the cells holding data change from one
        day to another, or if a value is outside the plausible range.
    """
    spec = SPECS[role]
    valid = block != fill
    per_day = valid.sum(axis=(1, 2))
    if not per_day.all():
        day = dates[int(np.argmin(per_day))]
        raise CheckFailedError(f"{role}: {day} has no data at all")
    mask = valid[0] if reference is None else reference
    changed = (valid != mask).any(axis=(1, 2))
    if changed.any():
        day = dates[int(np.argmax(changed))]
        cells = int((valid[int(np.argmax(changed))] != mask).sum())
        raise CheckFailedError(
            f"{role}: on {day} the cells holding data differ from the first day in {cells} "
            "cell(s). A source chunk may be missing"
        )
    values = block[:, mask]
    low, high = int(values.min()), int(values.max())
    if low < spec.low or high > spec.high:
        raise CheckFailedError(
            f"{role}: values run from {low / 10} to {high / 10} {spec.units}, outside the "
            f"plausible {spec.low / 10} to {spec.high / 10}. Unit or scale error?"
        )
    return mask


def prefetched[T, R](items: Sequence[T], fetch: Callable[[T], R], workers: int) -> Iterator[R]:
    """Yield ``fetch(item)`` in order, reading at most ``workers`` items ahead."""
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        waiting: deque[Future[R]] = deque()
        for item in items:
            waiting.append(pool.submit(fetch, item))
            if len(waiting) >= workers:
                yield waiting.popleft().result()
        while waiting:
            yield waiting.popleft().result()
    finally:
        # On an error or an interrupt, do not wait for reads that are still
        # going, and drop the ones not yet started.
        pool.shutdown(wait=False, cancel_futures=True)


def _blocks(days: slice, step: int) -> list[slice]:
    """Split a slice of days into blocks that end on the source's chunk boundaries."""
    edges = [days.start]
    edges += list(range((days.start // step + 1) * step, days.stop, step))
    edges.append(days.stop)
    return [slice(a, b) for a, b in itertools.pairwise(edges) if a < b]


class Progress:
    """What an unfinished build has copied so far, kept in a small file.

    Parameters
    ----------
    path
        The progress file.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.state: dict[str, dict[str, dict[str, int]]] = {}
        if path.is_file():
            self.state = json.loads(path.read_text(encoding="utf-8"))

    def done(self, role: str) -> dict[str, int]:
        """Return the blocks of a variable already copied: first day to cells repaired."""
        return self.state.setdefault(role, {}).setdefault("blocks", {})

    def repaired(self, role: str) -> dict[str, int]:
        """Return the cells repaired on each day, for the blocks already copied."""
        return self.state.setdefault(role, {}).setdefault("repaired", {})

    def save(self) -> None:
        """Write the file, replacing the old one in a single step."""
        scratch = self.path.with_suffix(".tmp")
        scratch.write_text(json.dumps(self.state), encoding="utf-8")
        scratch.replace(self.path)


def _copy_variable(
    role: str,
    cube: DailyCube,
    cfg: RunConfig,
    group: zarr.Group,
    progress: Progress,
    throttle: Throttle | None,
) -> tuple[dict[str, JsonValue], NDArray[np.bool_]]:
    spec = SPECS[role]
    where = cube.source.location()
    if cube.units != spec.units:
        raise CheckFailedError(f"{where}: units are {cube.units!r}, expected {spec.units!r}")
    grid = cfg.grid()
    rows, cols = box_slices(cube, grid)
    days = day_slice(cube, cfg.first_year, cfg.last_year)
    target = (
        store.array_of(group, role)
        if role in group
        else store.add_variable(
            group,
            role,
            ("time", "lat", "lon"),
            "int16",
            CHUNKS,
            cube.fill,
            {
                "long_name": spec.long_name,
                "units": spec.units,
                "scale_factor": 0.1,
                "add_offset": 0.0,
                "source": where,
            },
        )
    )
    blocks = _blocks(days, int(cube.array.chunks[0]))
    mask: NDArray[np.bool_] | None = None
    done, repaired = progress.done(role), progress.repaired(role)
    resumed = len(done)

    def fetch(span: slice) -> NDArray[np.int16]:
        if str(span.start) in done:
            local = slice(span.start - days.start, span.stop - days.start)
            return np.asarray(target[local, :, :], dtype=np.int16)
        return read_block(cube, span, rows, cols, throttle)

    day_sum = np.zeros(days.stop - days.start, dtype=np.int64)
    low, high = np.iinfo(np.int16).max, np.iinfo(np.int16).min
    started = time.monotonic()
    fetched = prefetched(blocks, fetch, WORKERS)
    for number, (span, block) in enumerate(zip(blocks, fetched, strict=True), start=1):
        dates = cube.dates[span]
        if spec.cap is not None:
            holds_data = block != cube.fill
            above = int(((block > spec.cap) & holds_data).sum())
            if above > MAX_ABOVE_CAP_IN_BLOCK * max(int(holds_data.sum()), 1):
                raise CheckFailedError(
                    f"{role}: {above} values between {dates[0]} and {dates[-1]} are above "
                    f"{spec.cap / 10} {spec.units}. That is too many to be bad pixels. "
                    "Unit or scale error?"
                )
            block, counts = repair_above(block, holds_data, spec.cap)
            repaired.update({str(d): int(n) for d, n in zip(dates, counts, strict=True) if n})
        mask = check_block(role, block, cube.fill, dates, mask)
        values = block[:, mask]
        low, high = min(low, int(values.min())), max(high, int(values.max()))
        offset = slice(span.start - days.start, span.stop - days.start)
        day_sum[offset] = values.sum(axis=1, dtype=np.int64)
        if str(span.start) not in done:
            target[offset, :, :] = block
            done[str(span.start)] = int(span.stop - span.start)
            progress.save()
        log.info("%s: block %d of %d (%s to %s)", role, number, len(blocks), dates[0], dates[-1])
    assert mask is not None
    cells = int(mask.sum())
    # Kept with the variable so that a later stage can tell a damaged copy from a sea cell.
    target.update_attributes({"cells_with_data": cells})
    years = cube.dates[days].astype("datetime64[Y]").astype(int) + 1970
    yearly: dict[str, JsonValue] = {
        str(year): round(
            float(day_sum[years == year].sum()) / (cells * (years == year).sum() * 10), 3
        )
        for year in range(cfg.first_year, cfg.last_year + 1)
    }
    n_repaired = sum(repaired.values())
    share = n_repaired / (cells * day_sum.size)
    if share > MAX_REPAIRED_SHARE:
        raise CheckFailedError(
            f"{role}: {n_repaired} cell-days above {SPECS[role].cap} tenths were repaired, "
            f"{share:.2e} of the data, more than the {MAX_REPAIRED_SHARE:.0e} allowed"
        )
    details: dict[str, JsonValue] = {
        "source": where,
        "source_last_updated": cube.last_updated or None,
        "days": int(day_sum.size),
        "first_day": str(cube.dates[days][0]),
        "last_day": str(cube.dates[days][-1]),
        "cells_with_data": cells,
        "cells_without_data": int(mask.size - cells),
        "minimum": low / 10,
        "maximum": high / 10,
        "units": spec.units,
        "yearly_mean_per_day": yearly,
        "repaired_cell_days": n_repaired,
        "repaired_by_day": dict(sorted(repaired.items())),
        "blocks_carried_over": resumed,
        "seconds": round(time.monotonic() - started, 1),
    }
    return details, mask


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``acquire`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        Not used: this stage reads no other stage.
    out
        Directory to fill.

    Returns
    -------
    dict
        The check report, kept in the provenance record.

    Raises
    ------
    CheckFailedError
        If a source is not laid out as expected or its data fails a check.
    """
    del inputs
    cubes = {
        "rainfall": open_daily(cfg.sources.rainfall),
        "tmax": open_daily(cfg.sources.tmax),
    }
    title = f"Daily rainfall and maximum temperature, run {cfg.name}"
    details, masks = _copy_all(cfg, out, cubes, STORE, title)
    _compare_masks(details, "rainfall", masks["rainfall"], "tmax", masks["tmax"])
    store.finish(out / STORE)
    details["stored_bytes"] = store.directory_bytes(out / STORE)
    return details


def build_tmin(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``acquire-tmin`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished output of ``acquire``: the cells that hold minimum
        temperature are compared with those that hold maximum temperature.
    out
        Directory to fill.

    Returns
    -------
    dict
        The check report, kept in the provenance record.

    Raises
    ------
    CheckFailedError
        If the settings name no minimum temperature source, if the source is
        not laid out as expected or if its data fails a check.
    """
    if cfg.sources.tmin is None:
        raise CheckFailedError("sources.tmin is not set: the run settings name no Tmin source")
    cubes = {"tmin": open_daily(cfg.sources.tmin)}
    title = f"Daily minimum temperature, run {cfg.name}"
    details, masks = _copy_all(cfg, out, cubes, TMIN_STORE, title)
    daily = zarr.open_group(inputs["acquire"] / STORE, mode="r")
    tmax = store.array_of(daily, "tmax")
    if tmax.shape != store.array_of(zarr.open_group(out / TMIN_STORE, mode="r"), "tmin").shape:
        raise CheckFailedError("tmin: the days or cells differ from those of the daily copy")
    tmax_mask = np.asarray(tmax[0, :, :]) != int(tmax.fill_value)
    _compare_masks(details, "tmin", masks["tmin"], "tmax", tmax_mask)
    store.finish(out / TMIN_STORE)
    details["stored_bytes"] = store.directory_bytes(out / TMIN_STORE)
    return details


def _copy_all(
    cfg: RunConfig, out: Path, cubes: Mapping[str, DailyCube], name: str, title: str
) -> tuple[dict[str, JsonValue], dict[str, NDArray[np.bool_]]]:
    """Copy and check each variable into one store, carrying on from an unfinished build."""
    first = next(iter(cubes.values()))
    dates = first.dates[day_slice(first, cfg.first_year, cfg.last_year)]
    progress = Progress(scratch_file(out, PROGRESS))
    if (out / name).exists() and progress.state:
        group = zarr.open_group(out / name, mode="r+")
        log.info("%s: carrying on from %s", name, out)
    else:
        shutil.rmtree(out / name, ignore_errors=True)
        progress.state = {}
        group = store.create(out / name, cfg.grid(), dates, {"title": title})
    remote = any(is_remote(cube.source) for cube in cubes.values())
    throttle = Throttle() if remote else None
    details: dict[str, JsonValue] = {}
    masks: dict[str, NDArray[np.bool_]] = {}
    for role, cube in cubes.items():
        details[role], masks[role] = _copy_variable(role, cube, cfg, group, progress, throttle)
    return details, masks


def _compare_masks(
    details: dict[str, JsonValue],
    one: str,
    one_mask: NDArray[np.bool_],
    other: str,
    other_mask: NDArray[np.bool_],
) -> None:
    """Stop the run if two variables hold data in too many different cells."""
    either = one_mask | other_mask
    one_only = one_mask ^ other_mask
    mismatch = float(one_only.sum()) / max(int(either.sum()), 1)
    if mismatch > MAX_MASK_MISMATCH:
        raise CheckFailedError(
            f"{mismatch:.1%} of cells hold data in one of {one} and {other} only, "
            f"more than the {MAX_MASK_MISMATCH:.0%} allowed"
        )
    details[f"cells_in_{one}_only"] = int((one_mask & ~other_mask).sum())
    details[f"cells_in_{other}_only"] = int((other_mask & ~one_mask).sum())
