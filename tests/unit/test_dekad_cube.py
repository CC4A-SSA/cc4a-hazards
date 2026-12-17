from pathlib import Path

import numpy as np
import pytest
import xarray as xr
import zarr

from cc4a_hazards import acquire, degree_days, dekad_cube, store, tmax_offset
from cc4a_hazards.config import RunConfig
from cc4a_hazards.dekad_cube import NO_COUNT, NO_DEGREE_DAYS, STORE, reduce_year
from cc4a_hazards.dekads import days_in_dekad, dekad_index
from cc4a_hazards.errors import CheckFailedError
from tests import synthetic
from tests.conftest import MakeRun

RAIN_FILL, TMAX_FILL = synthetic.RAIN_FILL, synthetic.TMAX_FILL
LADDER = (250, 300, 305, 350, 400)


def _year(year: int = 2020) -> np.ndarray:
    return np.arange(f"{year}-01-01", f"{year + 1}-01-01", dtype="datetime64[D]")


def _random_year(seed: int, year: int = 2020) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    dates = _year(year)
    shape = (dates.size, 3, 4)
    rain = np.where(rng.random(shape) < 0.3, rng.integers(1, 600, shape), 0).astype(np.int16)
    tmax = rng.integers(200, 421, shape).astype(np.int16)
    gaps = rng.random(shape) < 0.02
    rain[gaps] = RAIN_FILL
    tmax[gaps] = TMAX_FILL
    rain[:, 2, 3] = RAIN_FILL
    tmax[:, 2, 3] = TMAX_FILL
    return rain, tmax, dates


@pytest.mark.parametrize(("seed", "year"), [(1, 2020), (2, 2021)])
def test_reduce_year_matches_a_day_by_day_count(seed: int, year: int) -> None:
    rain, tmax, dates = _random_year(seed, year)
    got = reduce_year(rain, tmax, RAIN_FILL, TMAX_FILL, dates, LADDER)
    dekads = dekad_index(dates)
    for dekad in range(1, 37):
        days = dekads == dekad
        assert days.sum() == days_in_dekad(year, dekad)
        r, t = rain[days].astype(np.int64), tmax[days].astype(np.int64)
        r_ok, t_ok = r != RAIN_FILL, t != TMAX_FILL
        land = (slice(None), slice(0, 2))
        np.testing.assert_array_equal(got["rain_valid_days"][dekad - 1], r_ok.sum(axis=0))
        np.testing.assert_array_equal(got["tmax_valid_days"][dekad - 1], t_ok.sum(axis=0))
        np.testing.assert_array_equal(
            got["rain_sum"][dekad - 1][land], np.where(r_ok, r, 0).sum(axis=0)[land]
        )
        np.testing.assert_array_equal(
            got["rain_days"][dekad - 1][land], (r_ok & (r >= 10)).sum(axis=0)[land]
        )
        np.testing.assert_array_equal(
            got["rain_max"][dekad - 1][land], np.where(r_ok, r, -1).max(axis=0)[land]
        )
        np.testing.assert_array_equal(
            got["tmax_sum"][dekad - 1][land], np.where(t_ok, t, 0).sum(axis=0)[land]
        )
        np.testing.assert_array_equal(
            got["tmax_max"][dekad - 1][land], np.where(t_ok, t, -9999).max(axis=0)[land]
        )
        for k, rung in enumerate(LADDER):
            np.testing.assert_array_equal(
                got["hot_days"][dekad - 1, k][land], (t_ok & (t > rung)).sum(axis=0)[land]
            )


def test_a_cell_with_no_data_holds_the_fill_value_not_zero() -> None:
    rain, tmax, dates = _random_year(3)
    got = reduce_year(rain, tmax, RAIN_FILL, TMAX_FILL, dates, LADDER)
    assert (got["rain_valid_days"][:, 2, 3] == 0).all()
    assert (got["tmax_valid_days"][:, 2, 3] == 0).all()
    assert (got["rain_sum"][:, 2, 3] == -(2**31)).all()
    assert (got["rain_days"][:, 2, 3] == NO_COUNT).all()
    assert (got["rain_max"][:, 2, 3] == -(2**15)).all()
    assert (got["tmax_sum"][:, 2, 3] == -(2**31)).all()
    assert (got["tmax_max"][:, 2, 3] == -(2**15)).all()
    assert (got["hot_days"][:, :, 2, 3] == NO_COUNT).all()


def test_a_day_exactly_at_a_rung_is_not_hot() -> None:
    dates = _year()
    tmax = np.full((dates.size, 1, 1), 300, dtype=np.int16)
    tmax[:5] = 301
    rain = np.zeros_like(tmax)
    got = reduce_year(rain, tmax, RAIN_FILL, TMAX_FILL, dates, (299, 300, 301))
    assert got["hot_days"][0, :, 0, 0].tolist() == [10, 5, 0]
    assert got["hot_days"][1, :, 0, 0].tolist() == [10, 0, 0]


def test_a_missing_day_lowers_the_valid_count_and_is_left_out_of_sums() -> None:
    dates = _year()
    tmax = np.full((dates.size, 1, 1), 350, dtype=np.int16)
    rain = np.full((dates.size, 1, 1), 20, dtype=np.int16)
    tmax[3], rain[4] = TMAX_FILL, RAIN_FILL
    got = reduce_year(rain, tmax, RAIN_FILL, TMAX_FILL, dates, (300,))
    assert got["tmax_valid_days"][0, 0, 0] == 9
    assert got["hot_days"][0, 0, 0, 0] == 9
    assert got["tmax_sum"][0, 0, 0] == 9 * 350
    assert got["rain_valid_days"][0, 0, 0] == 9
    assert got["rain_sum"][0, 0, 0] == 9 * 20
    assert got["rain_days"][0, 0, 0] == 9


def test_reduce_year_needs_one_whole_calendar_year() -> None:
    dates = _year()[:200]
    values = np.zeros((200, 1, 1), dtype=np.int16)
    with pytest.raises(ValueError, match="one calendar year"):
        reduce_year(values, values, RAIN_FILL, TMAX_FILL, dates, (300,))


def _inputs(
    cfg: RunConfig, daily: Path, offset_c: float | None = None, se_c: float | None = None
) -> dict[str, Path]:
    """Return the inputs of ``dekads``: the two daily copies and an offset store.

    Without ``offset_c`` the offset is the uncorrected 0; with it, every land
    cell gets that offset. Minimum temperature is copied for the years the
    daily copy holds.
    """
    nights = daily.parent / "tmin"
    if not nights.exists():
        nights.mkdir()
        held = store.dates_of(zarr.open_group(daily / acquire.STORE, mode="r"))
        years = held.astype("datetime64[Y]").astype(int) + 1970
        same = cfg.model_copy(update={"first_year": int(years[0]), "last_year": int(years[-1])})
        acquire.build_tmin(same, {"acquire": daily}, nights)
    out = daily.parent / f"offset-{offset_c}-{se_c}"
    if out.exists():
        return {"acquire": daily, "acquire-tmin": nights, "tmax-offset": out}
    out.mkdir()
    tmax_offset.build(cfg, {"acquire": daily}, out)
    if offset_c is not None:
        group = zarr.open_group(out / tmax_offset.STORE, mode="r+")
        values = store.array_of(group, "offset")
        current = np.asarray(values[:])
        values[:] = np.where(np.isfinite(current), offset_c, np.nan).astype(np.float32)
        if se_c is not None:
            errors = store.array_of(group, "se")
            errors[:] = np.where(np.isfinite(current), se_c, np.nan).astype(np.float32)
    return {"acquire": daily, "acquire-tmin": nights, "tmax-offset": out}


@pytest.fixture
def cube(make_run: MakeRun, tmp_path: Path) -> xr.Dataset:
    cfg = make_run()
    daily, out = tmp_path / "daily", tmp_path / "dekads"
    daily.mkdir()
    out.mkdir()
    acquire.build(cfg, {}, daily)
    details = dekad_cube.build(cfg, _inputs(cfg, daily), out)
    assert details["dekads"] == 72
    assert details["most_valid_days_in_a_dekad"] == 11
    assert details["thresholds_c"] == [25.0, 30.0, 30.5, 35.0, 40.0]
    assert details["degree_day_bases_c"] == [8.0, 30.0]
    assert details["cell_days_tmin_above_tmax"] == 0
    opened: xr.Dataset = xr.open_zarr(out / STORE)
    return opened


def test_the_cube_sums_to_the_daily_data(cube: xr.Dataset) -> None:
    first = int((np.datetime64("2020-01-01") - synthetic.FIRST_DAY).astype(int))
    rain = synthetic.rainfall_values()[first : first + 731, 6:16, 6:18].astype(np.int64)
    tmax = synthetic.tmax_values()[first : first + 731, 6:16, 6:18].astype(np.int64)
    land = ~synthetic.ocean()[6:16, 6:18]
    total = np.where(rain == RAIN_FILL, 0, rain).sum(axis=0) / 10
    np.testing.assert_allclose(cube.rain_sum.sum("time").values[land], total[land])
    for rung in (25.0, 30.5, 40.0):
        hot = (tmax > round(rung * 10)).sum(axis=0)
        counted = cube.hot_days.sel(threshold=rung).sum("time").values
        np.testing.assert_array_equal(counted[land], hot[land])
    assert cube.rain_sum.isnull().values[:, ~land].all()
    assert cube.hot_days.isnull().values[:, :, ~land].all()


def test_the_cube_has_a_dekad_axis_and_plain_units(cube: xr.Dataset) -> None:
    assert cube.sizes == {
        "time": 72,
        "threshold": 5,
        "base": 2,
        "lat": 10,
        "lon": 12,
        "nv": 2,
    }
    assert [str(t)[:10] for t in cube.time.values[:4]] == [
        "2020-01-01",
        "2020-01-11",
        "2020-01-21",
        "2020-02-01",
    ]
    bounds = cube.time_bnds.values.astype("datetime64[D]")
    assert [str(day) for day in bounds[2]] == ["2020-01-21", "2020-02-01"]
    assert [str(day) for day in bounds[5]] == ["2020-02-21", "2020-03-01"]
    assert (np.diff(bounds, axis=1).astype(int).ravel() == cube.tmax_valid_days[:, 0, 0]).all()
    assert cube.hot_days.attrs["standard_name"] == (
        "number_of_days_with_air_temperature_above_threshold"
    )
    assert cube.threshold.attrs["units"] == "degC"
    assert cube.rain_sum.attrs["units"] == "mm"
    assert cube.tmax_valid_days.dtype == np.uint8
    valid = cube.tmax_valid_days.isel(lat=0, lon=0).values
    assert valid[:6].tolist() == [10, 10, 11, 10, 10, 9]
    assert (cube.tmax_valid_days.isel(lat=-1, lon=-1).values == 0).all()
    mean = cube.tmax_sum / cube.tmax_valid_days
    assert 20 <= float(mean.isel(lat=0, lon=0).min()) <= float(cube.tmax_max.max()) <= 42


def _daily_box() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the run's minimum and maximum temperature in degC, and its land cells."""
    first = int((np.datetime64("2020-01-01") - synthetic.FIRST_DAY).astype(int))
    tmax = synthetic.tmax_values()[first : first + 731, 6:16, 6:18] / 10
    tmin = synthetic.tmin_values()[first : first + 731, 6:16, 6:18] / 10
    return tmin, tmax, ~synthetic.ocean()[6:16, 6:18]


def test_degree_days_sum_to_the_daily_data(cube: xr.Dataset) -> None:
    tmin, tmax, land = _daily_box()
    for base in (8.0, 30.0):
        expected = degree_days.above(tmin, tmax, base).sum(axis=0)
        got = cube.degree_days.sel(base=base).sum("time").values
        # Each of the 72 dekads is rounded to a hundredth of a degree day.
        np.testing.assert_allclose(got[land], expected[land], atol=72 * 0.005)
    assert cube.degree_days.isnull().values[:, :, ~land].all()
    assert cube.degree_days.attrs["units"] == "K d"
    assert cube.base.attrs["units"] == "degC"
    # Above 30 degC, far fewer degree days than the maximum less 30 would give.
    by_maximum = np.maximum(tmax - 30, 0).sum(axis=0)
    assert (cube.degree_days.sel(base=30.0).sum("time").values[land] < by_maximum[land] / 2).all()


def test_minimum_temperature_sums_to_the_daily_data(cube: xr.Dataset) -> None:
    tmin, _, land = _daily_box()
    np.testing.assert_allclose(cube.tmin_sum.sum("time").values[land], tmin.sum(axis=0)[land])
    assert (cube.tmin_valid_days.values == cube.tmax_valid_days.values).all()
    assert cube.tmin_sum.isnull().values[:, ~land].all()


def test_degree_days_are_left_out_of_a_dekad_without_both_temperatures() -> None:
    dates = _year()
    shape = (dates.size, 1, 2)
    tmax = np.full(shape, 350, dtype=np.int16)
    tmin = np.full(shape, 250, dtype=np.int16)
    rain = np.zeros(shape, dtype=np.int16)
    tmin[:10, 0, 0] = TMAX_FILL
    tmax[3, 0, 1] = TMAX_FILL
    tmin[4, 0, 1] = TMAX_FILL
    got = reduce_year(
        rain,
        tmax,
        RAIN_FILL,
        TMAX_FILL,
        dates,
        (300,),
        tmin=tmin,
        tmin_fill=TMAX_FILL,
        bases=(300,),
    )
    assert got["degree_days"][0, 0, 0, 0] == NO_DEGREE_DAYS
    assert got["tmin_sum"][0, 0, 0] == -(2**31)
    # Eight days hold both: a day from 25 to 35 degC has 5 / pi degree days above 30.
    assert got["degree_days"][0, 0, 0, 1] == round(8 * 5 / np.pi * 100)
    assert got["tmin_valid_days"][0, 0, 1] == 9
    assert int(got["tmin_above_tmax"]) == 0


def test_degree_days_use_corrected_temperatures(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run()
    daily, shifted = tmp_path / "daily", tmp_path / "shifted"
    daily.mkdir()
    shifted.mkdir()
    acquire.build(cfg, {}, daily)
    dekad_cube.build(cfg, _inputs(cfg, daily, 1.5), shifted)
    cube = xr.open_zarr(shifted / STORE)
    tmin, tmax, land = _daily_box()
    # The offset comes off the minimum as well as the maximum: the daily range stays.
    expected = degree_days.above(tmin - 1.5, tmax - 1.5, 30.0).sum(axis=0)
    got = cube.degree_days.sel(base=30.0).sum("time").values
    np.testing.assert_allclose(got[land], expected[land], atol=72 * 0.005)
    np.testing.assert_allclose(
        cube.tmin_sum.sum("time").values[land], (tmin - 1.5).sum(axis=0)[land], atol=1e-6
    )


def test_without_bases_the_cube_has_no_degree_days(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run(degree_day_bases_c=[])
    daily, out = tmp_path / "daily", tmp_path / "dekads"
    daily.mkdir()
    out.mkdir()
    acquire.build(cfg, {}, daily)
    dekad_cube.build(cfg, _inputs(cfg, daily), out)
    cube = xr.open_zarr(out / STORE)
    assert "degree_days" not in cube
    assert "tmin_sum" in cube


def test_an_empty_ladder_is_refused(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run(heat_thresholds_c=[])
    with pytest.raises(CheckFailedError, match="needs a temperature ladder"):
        dekad_cube.build(cfg, {"acquire": tmp_path}, tmp_path)


def test_a_daily_copy_missing_days_is_refused(make_run: MakeRun, tmp_path: Path) -> None:
    daily, out = tmp_path / "daily", tmp_path / "dekads"
    daily.mkdir()
    out.mkdir()
    acquire.build(make_run(), {}, daily)
    longer = make_run(last_year=2022)
    with pytest.raises(CheckFailedError, match="does not hold every day of 2022"):
        dekad_cube.build(longer, _inputs(longer, daily), out)


def test_reducing_in_row_bands_gives_the_same_cube(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    daily, whole, banded = tmp_path / "daily", tmp_path / "whole", tmp_path / "banded"
    for directory in (daily, whole, banded):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    dekad_cube.build(cfg, _inputs(cfg, daily), whole)
    monkeypatch.setattr(dekad_cube, "ROW_BAND", 3)
    dekad_cube.build(cfg, _inputs(cfg, daily), banded)
    a = xr.open_zarr(whole / STORE, mask_and_scale=False)
    b = xr.open_zarr(banded / STORE, mask_and_scale=False)
    xr.testing.assert_identical(a.load(), b.load())


def test_a_damaged_daily_copy_is_refused(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run()
    daily, out = tmp_path / "daily", tmp_path / "dekads"
    daily.mkdir()
    out.mkdir()
    acquire.build(cfg, {}, daily)
    inputs = _inputs(cfg, daily)
    chunks = sorted((daily / acquire.STORE / "tmax" / "c").rglob("*"))
    lost = next(path for path in chunks if path.is_file())
    lost.unlink()
    with pytest.raises(CheckFailedError, match="the daily copy is damaged: in 2020, dekad 1"):
        dekad_cube.build(cfg, inputs, out)


def test_the_offset_is_subtracted_before_counting(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run()
    daily = tmp_path / "daily"
    plain, shifted = tmp_path / "plain", tmp_path / "shifted"
    for directory in (daily, plain, shifted):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    dekad_cube.build(cfg, _inputs(cfg, daily), plain)
    details = dekad_cube.build(cfg, _inputs(cfg, daily, 1.5), shifted)
    assert details["tmax_offset_median_c"] == 1.5
    a = xr.open_zarr(plain / STORE)
    b = xr.open_zarr(shifted / STORE)
    first = int((np.datetime64("2020-01-01") - synthetic.FIRST_DAY).astype(int))
    tmax = synthetic.tmax_values()[first : first + 731, 6:16, 6:18].astype(np.int64)
    land = ~synthetic.ocean()[6:16, 6:18]
    # Above 25 degC once corrected by 1.5 is above 26.5 degC as the source has it.
    counted = b.hot_days.sel(threshold=25.0).sum("time").values
    np.testing.assert_array_equal(counted[land], (tmax > 265).sum(axis=0)[land])
    np.testing.assert_allclose(
        (b.tmax_sum / b.tmax_valid_days).values,
        (a.tmax_sum / a.tmax_valid_days).values - 1.5,
        atol=1e-6,
    )
    np.testing.assert_allclose(b.tmax_max.values, a.tmax_max.values - 1.5, atol=1e-6)
    assert int(b.hot_days.sum()) < int(a.hot_days.sum())
    assert (b.tmax_valid_days.values == a.tmax_valid_days.values).all()


def test_the_minimum_takes_its_own_offset_where_one_is_set(
    make_run: MakeRun, tmp_path: Path
) -> None:
    cfg = make_run()
    daily = tmp_path / "daily"
    shared, own = tmp_path / "shared", tmp_path / "own"
    for directory in (daily, shared, own):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    inputs = _inputs(cfg, daily, 1.0)
    dekad_cube.build(cfg, inputs, shared)
    nights = tmp_path / "tmin-offset"
    nights.mkdir()
    tmax_offset.build_tmin(cfg, inputs, nights)
    group = zarr.open_group(nights / tmax_offset.TMIN_STORE, mode="r+")
    values = store.array_of(group, "offset")
    current = np.asarray(values[:])
    values[:] = np.where(np.isfinite(current), 3.0, np.nan).astype(np.float32)
    # Without the mark the store is the uncorrected one, and the maximum's offset is used.
    assert dekad_cube.build(cfg, {**inputs, "tmin-offset": nights}, own)["tmin_offset"] == (
        "maximum's"
    )
    group.attrs["corrected"] = 1
    again = tmp_path / "again"
    again.mkdir()
    details = dekad_cube.build(cfg, {**inputs, "tmin-offset": nights}, again)
    assert details["tmin_offset_median_c"] == 3.0
    a = xr.open_zarr(shared / STORE)
    b = xr.open_zarr(again / STORE)
    np.testing.assert_allclose(
        (b.tmin_sum / b.tmin_valid_days).values,
        (a.tmin_sum / a.tmin_valid_days).values - 2.0,
        atol=1e-6,
    )
    np.testing.assert_allclose(b.tmax_max.values, a.tmax_max.values, atol=1e-6)


def test_the_offset_can_be_moved_by_its_standard_error(make_run: MakeRun, tmp_path: Path) -> None:
    daily = tmp_path / "daily"
    central, shifted = tmp_path / "central", tmp_path / "shifted"
    for directory in (daily, central, shifted):
        directory.mkdir()
    cfg = make_run()
    acquire.build(cfg, {}, daily)
    dekad_cube.build(cfg, _inputs(cfg, daily, 1.0, 0.5), central)
    moved = make_run(tmax_offset_shift_se=-2)
    details = dekad_cube.build(moved, _inputs(moved, daily, 1.0, 0.5), shifted)
    assert details["tmax_offset_shift_se"] == -2
    assert details["tmax_offset_median_c"] == 0.0
    a = xr.open_zarr(central / STORE)
    b = xr.open_zarr(shifted / STORE)
    # Offset 1.0 less two standard errors of 0.5 is no correction at all.
    np.testing.assert_allclose(b.tmax_max.values, a.tmax_max.values + 1.0, atol=1e-6)
