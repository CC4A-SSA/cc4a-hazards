from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards import acquire, onset
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.onset import (
    ANNUAL,
    BIANNUAL,
    DRY,
    NO_DATE,
    annual_season,
    biannual_seasons,
    day_of_year,
    harmonic_ratio,
    mean_cycle,
    yearly,
)
from tests import synthetic
from tests.conftest import MakeRun


def _days(first: int = 2015, last: int = 2021) -> np.ndarray:
    return np.arange(f"{first}-01-01", f"{last + 1}-01-01", dtype="datetime64[D]")


def _rain(
    dates: np.ndarray, wet: list[tuple[int, int]], seed: int = 1, shift: int = 0
) -> np.ndarray:
    """Daily rain: 8 mm on the wet days of each year (days after 1 January), a little noise."""
    rng = np.random.default_rng(seed)
    doy = day_of_year(dates)
    rain = rng.uniform(0, 0.5, dates.size)
    for first, last in wet:
        rain[(doy >= first + shift) & (doy <= last + shift)] += 8.0
    return rain


def test_day_of_year_leaves_out_29_february() -> None:
    doy = day_of_year(
        np.array(["2020-02-28", "2020-02-29", "2020-03-01", "2021-03-01"], dtype="datetime64[D]")
    )
    assert doy.tolist() == [58, -1, 59, 59]


def test_one_season_is_found_where_it_rains() -> None:
    dates = _days()
    rain = _rain(dates, [(100, 199)])[:, None]
    cycle = mean_cycle(rain, day_of_year(dates))
    assert harmonic_ratio(cycle)[0] < 1
    start, end = annual_season(cycle)
    assert abs(int(start[0]) - 100) <= 1
    assert abs(int(end[0]) - 199) <= 1


def test_a_season_across_new_year_ends_after_day_364() -> None:
    dates = _days()
    rain = _rain(dates, [(330, 364), (0, 60)])[:, None]
    start, end = annual_season(mean_cycle(rain, day_of_year(dates)))
    assert abs(int(start[0]) - 330) <= 1
    assert abs(int(end[0]) - (365 + 60)) <= 1


def test_two_seasons_are_found_and_named() -> None:
    dates = _days()
    rain = _rain(dates, [(70, 140), (285, 345)])[:, None]
    cycle = mean_cycle(rain, day_of_year(dates))
    assert harmonic_ratio(cycle)[0] > 1
    s1, e1, s2, e2 = biannual_seasons(cycle)
    # The 30-day running mean moves an abrupt start a few days earlier; the yearly
    # search, on unsmoothed rain, finds the day itself.
    for got, want in ((s1, 70), (e1, 140), (s2, 285), (e2, 345)):
        assert abs(int(got[0]) - want) <= 10
    mean_daily = cycle.mean(axis=0)
    pad = np.array([20])
    o1, c1, _ = yearly(rain, dates, mean_daily, s1, e1, pad, 2017)
    o2, c2, _ = yearly(rain, dates, mean_daily, s2, e2, pad, 2017)
    assert abs(int(o1[0]) - 70) <= 1
    assert abs(int(c1[0]) - 140) <= 1
    assert abs(int(o2[0]) - 285) <= 1
    assert abs(int(c2[0]) - 345) <= 1


def test_each_year_finds_its_own_onset() -> None:
    dates = _days()
    rain = _rain(dates, [(100, 199)])
    late = (dates >= np.datetime64("2018-01-01")) & (dates < np.datetime64("2019-01-01"))
    rain[late] = _rain(dates, [(100, 199)], shift=15)[late]
    cycle = mean_cycle(rain[:, None], day_of_year(dates))
    start, end = annual_season(cycle)
    mean_daily = cycle.mean(axis=0)
    pad = np.array([50])
    o17, c17, f17 = yearly(rain[:, None], dates, mean_daily, start, end, pad, 2017)
    o18, c18, _ = yearly(rain[:, None], dates, mean_daily, start, end, pad, 2018)
    assert abs(int(o17[0]) - 100) <= 1
    assert abs(int(c17[0]) - 199) <= 1
    assert abs(int(o18[0]) - 115) <= 1
    assert abs(int(c18[0]) - 214) <= 1
    assert f17[0] == 0


def test_a_year_without_rains_is_flagged_as_no_season() -> None:
    dates = _days()
    rain = _rain(dates, [(100, 199)])
    dry = (dates >= np.datetime64("2018-01-01")) & (dates < np.datetime64("2019-01-01"))
    rain[dry] = 0.0
    cycle = mean_cycle(rain[:, None], day_of_year(dates))
    start, end = annual_season(cycle)
    got, _, flags = yearly(
        rain[:, None], dates, cycle.mean(axis=0), start, end, np.array([50]), 2018
    )
    assert got[0] == NO_DATE
    assert flags[0] == onset.NO_SEASON


def test_a_year_outside_the_record_or_with_a_gap_has_no_onset() -> None:
    dates = _days()
    rain = _rain(dates, [(100, 199)])
    cycle = mean_cycle(rain[:, None], day_of_year(dates))
    start, end = annual_season(cycle)
    pad = np.array([50])
    mean_daily = cycle.mean(axis=0)
    beyond, _, _ = yearly(rain[:, None], dates, mean_daily, start, end, pad, 2030)
    assert beyond[0] == NO_DATE
    rain[(dates == np.datetime64("2017-05-01"))] = np.nan
    gap, _, _ = yearly(rain[:, None], dates, mean_daily, start, end, pad, 2017)
    assert gap[0] == NO_DATE
    none, _, _ = yearly(rain[:, None], dates, mean_daily, np.array([-1]), end, pad, 2017)
    assert none[0] == NO_DATE


def _long_run(make_run: MakeRun) -> object:
    dates = _days(2015, 2021)
    shape = (dates.size, synthetic.NROWS, synthetic.NCOLS)
    doy = day_of_year(dates)
    rain = np.zeros(shape, dtype=np.int16)
    rain[:, :, :7] = (_rain(dates, [(100, 199)]) * 10).astype(np.int16)[:, None, None]
    rain[:, :, 7:12] = (_rain(dates, [(70, 140), (285, 345)]) * 10).astype(np.int16)[:, None, None]
    rain[:, :, 12:] = 0
    rain[:, synthetic.ocean()] = synthetic.RAIN_FILL
    tmax = np.full(shape, 300, dtype=np.int16)
    tmax[:, synthetic.ocean()] = synthetic.TMAX_FILL
    del doy
    return make_run(
        rainfall=synthetic.SourceSpec("precip", "mm", synthetic.RAIN_FILL, rain, dates=dates),
        tmax=synthetic.SourceSpec("Tmax", "degC", synthetic.TMAX_FILL, tmax, dates=dates),
        first_year=2015,
        last_year=2021,
    )


def test_the_stage_writes_regimes_and_yearly_dates(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = _long_run(make_run)
    daily, out = tmp_path / "daily", tmp_path / "onset"
    daily.mkdir()
    out.mkdir()
    acquire.build(cfg, {}, daily)  # type: ignore[arg-type]
    details = onset.build(cfg, {"acquire": daily}, out)  # type: ignore[arg-type]
    assert details["years"] == [2016, 2020]
    layer = xr.open_zarr(out / onset.STORE, mask_and_scale=False)
    regime = layer.regime.values
    # The run's box covers source columns 6 to 17: 6 one-season columns, 5 two, 1 dry.
    assert (regime[:, :1] == ANNUAL).all()
    assert (regime[:, 1:6] == BIANNUAL).all()
    assert (regime[:6, 6:] == DRY).all()
    first = layer.onset.sel(season=1).values[:, 0, 0]
    assert (np.abs(first - 100) <= 1).all()
    second = layer.onset.sel(season=2).values[:, 0, 2]
    assert (np.abs(second - 285) <= 3).all()
    assert (layer.onset.sel(season=2).values[:, 0, 0] == NO_DATE).all()


def test_a_run_too_short_is_refused(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run()
    daily = tmp_path / "daily"
    daily.mkdir()
    acquire.build(cfg, {}, daily)
    cfg2 = make_run(first_year=2020, last_year=2021)
    with pytest.raises(CheckFailedError, match="at least three years"):
        onset.build(cfg2, {"acquire": daily}, tmp_path)
