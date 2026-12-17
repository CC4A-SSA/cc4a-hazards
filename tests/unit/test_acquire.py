import dataclasses
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards.acquire import (
    STORE,
    TMIN_STORE,
    _blocks,
    build,
    build_tmin,
    prefetched,
    repair_above,
)
from cc4a_hazards.errors import CheckFailedError
from tests import synthetic
from tests.conftest import MakeRun

BOX = (slice(6, 16), slice(6, 18))
"""Rows and columns of the run's box inside the synthetic sources."""
FIRST = int((np.datetime64("2020-01-01") - synthetic.FIRST_DAY).astype(int))
DAYS = slice(FIRST, FIRST + 731)


def test_the_copy_holds_the_source_values_for_the_box_and_years(
    make_run: MakeRun, tmp_path: Path
) -> None:
    out = tmp_path / "out"
    out.mkdir()
    details = build(make_run(), {}, out)
    ds = xr.open_zarr(out / STORE, mask_and_scale=False)
    assert ds.sizes == {"time": 731, "lat": 10, "lon": 12}
    np.testing.assert_array_equal(ds.rainfall.values, synthetic.rainfall_values()[DAYS, *BOX])
    np.testing.assert_array_equal(ds.tmax.values, synthetic.tmax_values()[DAYS, *BOX])
    assert details["cells_in_rainfall_only"] == 0
    assert details["cells_in_tmax_only"] == 0
    rain = details["rainfall"]
    assert isinstance(rain, dict)
    assert rain["first_day"] == "2020-01-01"
    assert rain["last_day"] == "2021-12-31"
    assert rain["cells_without_data"] == int(synthetic.ocean()[BOX].sum())
    assert rain["source_last_updated"] == "2026-01-01"


def test_minimum_temperature_is_copied_to_a_store_of_its_own(
    make_run: MakeRun, tmp_path: Path
) -> None:
    cfg = make_run()
    daily, out = tmp_path / "daily", tmp_path / "tmin"
    daily.mkdir()
    out.mkdir()
    build(cfg, {}, daily)
    details = build_tmin(cfg, {"acquire": daily}, out)
    ds = xr.open_zarr(out / TMIN_STORE, mask_and_scale=False)
    assert ds.sizes == {"time": 731, "lat": 10, "lon": 12}
    np.testing.assert_array_equal(ds.tmin.values, synthetic.tmin_values()[DAYS, *BOX])
    assert ds.tmin.attrs["long_name"] == "Daily minimum 2 m air temperature"
    assert details["cells_in_tmin_only"] == 0
    assert details["cells_in_tmax_only"] == 0
    nights = details["tmin"]
    assert isinstance(nights, dict)
    assert nights["cells_without_data"] == int(synthetic.ocean()[BOX].sum())


def test_a_run_without_a_minimum_temperature_source_is_refused(
    make_run: MakeRun, tmp_path: Path
) -> None:
    sources = make_run().sources.model_dump()
    sources["tmin"] = None
    with pytest.raises(CheckFailedError, match=r"sources\.tmin is not set"):
        build_tmin(make_run(sources=sources), {"acquire": tmp_path}, tmp_path)


def test_the_copy_reads_as_plain_degrees_and_millimetres(make_run: MakeRun, tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    build(make_run(), {}, out)
    ds = xr.open_zarr(out / STORE)
    assert str(ds.time.values[0])[:10] == "2020-01-01"
    assert ds.tmax.attrs["units"] == "degC"
    assert float(ds.tmax.isel(time=0, lat=0, lon=0)) == synthetic.tmax_values()[FIRST, 6, 6] / 10
    assert bool(ds.tmax.isel(time=0, lat=-1, lon=-1).isnull())
    assert float(ds.lat[0]) == 1.75
    assert float(ds.lon[0]) == 33.25


def test_impossible_temperatures_are_repaired_and_counted(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # One repair is a large share of a store this small, so allow more than the default.
    monkeypatch.setattr("cc4a_hazards.acquire.MAX_REPAIRED_SHARE", 1e-3)
    spec = synthetic.tmax_spec()
    spec.values[FIRST + 5, 8, 8] = 910
    out = tmp_path / "out"
    out.mkdir()
    details = build(make_run(tmax=spec), {}, out)
    tmax = details["tmax"]
    assert isinstance(tmax, dict)
    assert tmax["repaired_cell_days"] == 1
    assert tmax["repaired_by_day"] == {"2020-01-06": 1}
    stored = xr.open_zarr(out / STORE, mask_and_scale=False).tmax.values[5, 2, 2]
    around = synthetic.tmax_values()[FIRST + 5, 6:11, 6:11]
    assert stored == int(np.median(np.delete(around.ravel(), 12)))


def test_repair_uses_only_valid_neighbours_and_falls_back_to_the_cap() -> None:
    block = np.full((1, 3, 3), 300, dtype=np.int16)
    block[0, 1, 1] = 900
    valid = np.ones((1, 3, 3), dtype=bool)
    repaired, counts = repair_above(block, valid, 570)
    assert repaired[0, 1, 1] == 300
    assert counts.tolist() == [1]
    assert block[0, 1, 1] == 900

    alone = np.full((1, 1, 1), 900, dtype=np.int16)
    repaired, counts = repair_above(alone, np.ones((1, 1, 1), dtype=bool), 570)
    assert repaired[0, 0, 0] == 570

    cool = block.clip(max=500)
    untouched, counts = repair_above(cool, valid, 570)
    assert untouched is cool
    assert counts.tolist() == [0]


def _broken(kind: str) -> tuple[dict[str, synthetic.SourceSpec], str]:
    rain, tmax = synthetic.rainfall_spec(), synthetic.tmax_spec()
    if kind == "empty day":
        rain.values[FIRST + 200] = synthetic.RAIN_FILL
        return {"rainfall": rain}, "2020-07-19 has no data at all"
    if kind == "lost chunk":
        tmax.values[FIRST + 400, 6:9, 6:9] = synthetic.TMAX_FILL
        return {"tmax": tmax}, "differ from the first day in 9 cell"
    if kind == "scale error":
        rain.values[FIRST + 10, 7, 7] = 20000
        return {"rainfall": rain}, "outside the plausible 0.0 to 1500.0"
    if kind == "kelvin":
        tmax.values[:] = np.where(tmax.values == synthetic.TMAX_FILL, tmax.values, -400)
        return {"tmax": tmax}, "outside the plausible -25.0 to 62.0"
    if kind == "units":
        return {"tmax": dataclasses.replace(tmax, units="K")}, "units are 'K', expected 'degC'"
    if kind == "many repairs":
        tmax.values[FIRST, 6:8, 6:8] = 900
        return {"tmax": tmax}, "more than the 1e-05 allowed"
    if kind == "kelvin above zero":
        tmax.values[:] = np.where(tmax.values == synthetic.TMAX_FILL, tmax.values, 3000)
        return {"tmax": tmax}, "too many to be bad pixels. Unit or scale error"
    if kind == "masks differ":
        rain.values[:, 6:9, 6:9] = synthetic.RAIN_FILL
        return {"rainfall": rain}, "hold data in one of rainfall and tmax only"
    raise AssertionError(kind)


@pytest.mark.parametrize(
    "kind",
    [
        "empty day",
        "lost chunk",
        "scale error",
        "kelvin",
        "kelvin above zero",
        "units",
        "many repairs",
        "masks differ",
    ],
)
def test_data_that_cannot_be_trusted_stops_the_run(
    make_run: MakeRun, tmp_path: Path, kind: str
) -> None:
    sources, message = _broken(kind)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(CheckFailedError, match=message):
        build(make_run(**sources), {}, out)


def test_blocks_end_on_the_source_chunk_boundaries() -> None:
    assert _blocks(slice(31, 400), 128) == [
        slice(31, 128),
        slice(128, 256),
        slice(256, 384),
        slice(384, 400),
    ]
    assert _blocks(slice(128, 256), 128) == [slice(128, 256)]
    assert _blocks(slice(5, 9), 128) == [slice(5, 9)]


def test_prefetched_keeps_order() -> None:
    assert list(prefetched(range(10), lambda i: i * i, workers=3)) == [i * i for i in range(10)]
    assert list(prefetched([], lambda i: i, workers=3)) == []
