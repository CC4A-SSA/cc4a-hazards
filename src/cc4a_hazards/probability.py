"""The ``probability`` stage: seasons by severity, per crop and hazard.

The stage itself is not built: it reads the season sums of the ``seasons`` stage, which
does not exist yet. What is here is the part of it that is decided, so that it can be
tested now and called by the stage's builder when it is written.

- :func:`validity_layers` (decision 0022): for one crop and hazard, the flag of each
  season against the loss function's range of validity, and each cell's share of
  seasons outside it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from cc4a_hazards import validity


@dataclass(frozen=True)
class Layer:
    """One variable the stage writes: its values, dimension names and attributes."""

    values: NDArray[np.generic]
    dims: tuple[str, ...]
    attrs: dict[str, validity.AttrValue]


def validity_layers(
    metric: NDArray[np.floating],
    held: NDArray[np.bool_],
    dims: tuple[str, ...],
    *,
    commodity: str,
    hazard: str,
    table: Sequence[validity.ValidRange] | None = None,
    cycle_class: NDArray[np.integer] | None = None,
    class_names: Sequence[str] = (),
    source: dict[str, str] | None = None,
) -> dict[str, Layer]:
    """Flag one crop's seasons against its loss function's range of validity.

    Parameters
    ----------
    metric
        The season metric of the loss function, in its units, with ``year`` first.
    held
        Where a season took place, broadcastable to ``metric``.
    dims
        Dimension names of ``metric``, starting with ``"year"``.
    commodity, hazard
        The loss function's row in the evidence table, as the stage chose it.
    table
        Ranges of validity; the snapshot shipped with the package when ``None``.
    cycle_class, class_names
        Each cell's maturity class number as the calendar stores it, and the crop's
        class names. Without them every season is judged on the range for all classes.
    source
        Where the table came from; the shipped snapshot's record when ``table`` is ``None``.

    Returns
    -------
    dict
        ``beyond_valid_range`` (``int8``, ``dims``) and ``share_beyond_valid_range``
        (``float32``, ``dims`` without ``year``).

    Raises
    ------
    ValueError
        If ``dims`` does not start with ``"year"`` or does not match ``metric``.
    """
    if not dims or dims[0] != "year" or len(dims) != np.ndim(metric):
        raise ValueError(f"dims {dims} must start with 'year' and match the metric")
    if table is None:
        table = validity.load_table()
        source = validity.snapshot_source() if source is None else source
    valid = validity.range_for(table, commodity, hazard)
    if cycle_class is None:
        flags = validity.flag(metric, held, valid)
    else:
        flags = validity.flag_by_class(
            metric, held, cycle_class, class_names, table, commodity, hazard
        )
    attrs = validity.flag_attrs(valid)
    if cycle_class is not None:
        attrs["comment"] = (
            f"{attrs['comment']} Ranges by maturity class where the table gives them; "
            "the valid_* attributes are those for all classes."
        )
    if source is not None:
        attrs |= {f"valid_source_{k}": v for k, v in sorted(source.items())}
    share_attrs: dict[str, validity.AttrValue] = {
        "long_name": "Share of years whose season is outside the loss function's range of validity",
        "units": "1",
        "comment": "Counts only seasons with a stated range; missing where none has one.",
    }
    return {
        "beyond_valid_range": Layer(flags, dims, attrs),
        "share_beyond_valid_range": Layer(validity.share_beyond(flags, 0), dims[1:], share_attrs),
    }
