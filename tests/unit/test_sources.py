import dataclasses
from pathlib import Path

import numpy as np
import pytest

from cc4a_hazards.config import Source
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.grid import Grid
from cc4a_hazards.sources import (
    Throttle,
    _storage_options,
    box_slices,
    chunks_in,
    day_slice,
    is_remote,
    open_daily,
    read_block,
    retry,
)
from tests import synthetic


def _source(path: Path, variable: str) -> Source:
    return Source(
        url=str(path.parent), revision=synthetic.REVISION, store=path.name, variable=variable
    )


@pytest.fixture
def tmax(tmp_path: Path) -> Source:
    path = synthetic.write_source(tmp_path / "tmax.zarr", synthetic.tmax_spec())
    return _source(path, "Tmax")


def test_a_remote_source_is_read_at_its_pinned_revision() -> None:
    source = Source(
        url="https://example.org/datasets/x/", revision="a" * 40, store="x.zarr", variable="v"
    )
    assert source.location() == f"https://example.org/datasets/x/resolve/{'a' * 40}/x.zarr"


def test_open_daily_reads_axes_and_layout_without_reading_values(tmax: Source) -> None:
    cube = open_daily(tmax)
    assert cube.dates[0] == synthetic.FIRST_DAY
    assert cube.dates[-1] == synthetic.LAST_DAY
    assert cube.fill == synthetic.TMAX_FILL
    assert cube.units == "degC"
    assert cube.last_updated == "2026-01-01"
    assert cube.grid() == Grid(res=0.5, west=30.0, north=5.0, ncols=20, nrows=20)


def test_box_is_cut_by_position_and_days_by_date(tmax: Source) -> None:
    cube = open_daily(tmax)
    grid = Grid.from_bbox(33.0, -3.0, 39.0, 2.0, 0.5)
    rows, cols = box_slices(cube, grid)
    assert (rows, cols) == (slice(6, 16), slice(6, 18))
    days = day_slice(cube, 2020, 2021)
    assert cube.dates[days][0] == np.datetime64("2020-01-01")
    assert cube.dates[days].size == 366 + 365
    block = read_block(cube, slice(days.start, days.start + 3), rows, cols)
    assert block.dtype == np.int16
    expected = synthetic.tmax_values()[days.start : days.start + 3, 6:16, 6:18]
    np.testing.assert_array_equal(block, expected)


@pytest.mark.parametrize(
    ("grid", "message"),
    [
        (Grid(res=0.5, west=33.25, north=2.0, ncols=4, nrows=4), "not on the source lattice"),
        (Grid(res=0.25, west=33.0, north=2.0, ncols=4, nrows=4), "not on the source lattice"),
        (Grid(res=0.5, west=38.0, north=2.0, ncols=8, nrows=4), "outside the source"),
        (Grid(res=0.5, west=29.0, north=2.0, ncols=4, nrows=4), "outside the source"),
    ],
)
def test_a_grid_off_the_lattice_or_outside_is_refused(
    tmax: Source, grid: Grid, message: str
) -> None:
    with pytest.raises(CheckFailedError, match=message):
        box_slices(open_daily(tmax), grid)


def test_years_the_source_does_not_cover_are_refused(tmax: Source) -> None:
    cube = open_daily(tmax)
    with pytest.raises(CheckFailedError, match="does not cover 2019 to 2020"):
        day_slice(cube, 2019, 2020)
    with pytest.raises(CheckFailedError, match="does not cover 2021 to 2022"):
        day_slice(cube, 2021, 2022)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"dtype": "float32"}, "type float32, expected int16"),
        ({"scale_factor": 1.0}, "scale 1.0"),
        ({"dims": ("time", "y", "x")}, "dimensions"),
        ({"time_units": "hours since 1980-01-01"}, "time units"),
        ({"dates": synthetic.days()[::2]}, "does not step one day at a time"),
    ],
)
def test_a_source_laid_out_differently_is_refused(
    tmp_path: Path, change: dict[str, object], message: str
) -> None:
    spec = dataclasses.replace(synthetic.tmax_spec(), **change)  # type: ignore[arg-type]
    if "dates" in change:
        spec.values = spec.values[::2]
    path = synthetic.write_source(tmp_path / "odd.zarr", spec)
    with pytest.raises(CheckFailedError, match=message):
        open_daily(_source(path, "Tmax"))


def test_a_missing_variable_is_refused(tmax: Source) -> None:
    with pytest.raises(CheckFailedError, match="no Zarr version 3 array 'Tavg'"):
        open_daily(tmax.model_copy(update={"variable": "Tavg"}))


def test_retry_tries_again_then_gives_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cc4a_hazards.sources.time.sleep", lambda _: None)
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise OSError("reset")
        return "ok"

    assert retry(flaky, "read") == "ok"
    assert calls["n"] == 3

    def broken() -> str:
        raise OSError("down")

    with pytest.raises(OSError, match="down"):
        retry(broken, "read", tries=2)


def test_a_rate_limit_reply_gets_a_long_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    pauses: list[float] = []
    monkeypatch.setattr("cc4a_hazards.sources.time.sleep", pauses.append)

    class LimitedError(Exception):
        status = 429

    calls = {"n": 0}

    def limited() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise LimitedError
        return "ok"

    assert retry(limited, "read") == "ok"
    assert pauses == [60.0, 120.0]


def test_throttle_spaces_requests_out(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = {"now": 100.0}
    monkeypatch.setattr("cc4a_hazards.sources.time.monotonic", lambda: clock["now"])
    monkeypatch.setattr("cc4a_hazards.sources.time.sleep", lambda _: None)
    throttle = Throttle(per_second=10)
    assert throttle.wait(30) == 0.0  # the first block goes at once and uses three seconds
    assert throttle.wait(10) == pytest.approx(3.0)
    assert throttle.wait(10) == pytest.approx(4.0)
    clock["now"] = 200.0
    assert throttle.wait(10) == 0.0


def test_a_block_counts_the_source_chunks_it_touches(tmax: Source) -> None:
    cube = open_daily(tmax)  # chunks of 128 days by 16 by 16 cells
    assert chunks_in(cube, slice(0, 128), slice(0, 16), slice(0, 16)) == 1
    assert chunks_in(cube, slice(100, 300), slice(6, 16), slice(6, 18)) == 3 * 1 * 2
    waits: list[int] = []

    class Counting(Throttle):
        def wait(self, requests: int) -> float:
            waits.append(requests)
            return 0.0

    read_block(cube, slice(100, 300), slice(6, 16), slice(6, 18), Counting())
    assert waits == [6]


def test_a_token_is_sent_to_the_hub_only(monkeypatch: pytest.MonkeyPatch, tmax: Source) -> None:
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert _storage_options("https://huggingface.co/datasets/x/resolve/abc/x.zarr") is None
    monkeypatch.setenv("HF_TOKEN", "not-a-real-token")
    assert _storage_options("https://huggingface.co/datasets/x/resolve/abc/x.zarr") == {
        "headers": {"Authorization": "Bearer not-a-real-token"}
    }
    assert _storage_options("https://example.org/x.zarr") is None
    assert _storage_options("/data/x.zarr") is None
    assert not is_remote(tmax)
    assert open_daily(tmax).units == "degC"  # a local source opens with the token set


def test_a_fill_value_that_is_not_the_no_data_value_is_refused(tmp_path: Path) -> None:
    path = synthetic.write_source(tmp_path / "tmax.zarr", synthetic.tmax_spec(), array_fill=0)
    with pytest.raises(CheckFailedError, match="fills missing chunks with 0"):
        open_daily(_source(path, "Tmax"))
