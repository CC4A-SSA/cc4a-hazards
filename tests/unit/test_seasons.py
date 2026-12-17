from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards import season_calendar, seasons, validity
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.onset import NO_DATE, NO_SEASON
from cc4a_hazards.season_calendar import CycleMethod
from cc4a_hazards.validity import ABOVE, NOT_STATED, LossRow
from cc4a_hazards.validity import NO_SEASON as NO_SEASON_FLAG
from tests.conftest import MakeRun
from tests.unit.test_season_calendar import METHODS, _build, _seasonal_run

ROWS_TEXT = (
    "commodity,hazard,form,metric,metric_base_c,confidence,status,"
    "valid_metric_min,valid_metric_max,valid_cycle_class,valid_basis,"
    "window_start_frac,window_end_frac\n"
    "maize,drought,ky_shortfall,rain,,low,s,,,,,,\n"
    "maize,heat,exp_dd,dd,10,low,s,,500,all,test,0.5,0.9\n"
    "sorghum,heat,exp_dd,dd,10,low,s,,,,,,\n"
    "cowpea,heat,deferred_evidence,,,low,s,,,,,,\n"
)


def test_dekads_of_two_years_have_their_midpoints_in_order() -> None:
    mids = seasons.MIDPOINTS
    assert mids.shape == (72,)
    assert mids[0] == 5.0
    assert mids[2] == pytest.approx(20 + 11 / 2)  # 21 to 31 January
    assert mids[36] == 365 + 5.0
    assert (np.diff(mids) > 0).all()


def test_a_dekad_is_in_a_window_when_its_midpoint_is() -> None:
    first = np.array([0.0, 5.0, 6.0, 360.0, np.nan])
    end = np.array([30.0, 15.0, 15.0, 380.0, 50.0])
    start, stop = seasons.window_dekads(first, end)
    assert start.tolist() == [0, 0, 1, 36, 0]
    assert stop.tolist() == [3, 1, 1, 37, 0]


def test_window_sums_need_every_dekad_and_the_whole_window() -> None:
    steps = 2 * 36
    values = np.ones((steps, 3))
    held = np.ones_like(values, dtype=bool)
    held[40, 1] = False  # a gap in the second year of cell 1
    start = np.array([0, 0, 30])
    stop = np.array([10, 10, 40])  # cell 2 runs into the next year
    sums = seasons.window_sums(values, held, start, stop, np.array([0, 36]))
    assert sums[:, 0].tolist() == [10.0, 10.0]
    assert sums[0, 1] == 10.0
    assert np.isnan(sums[1, 1])
    assert sums[0, 2] == 10.0
    assert np.isnan(sums[1, 2])  # runs past the end of the record
    empty = seasons.window_sums(
        values, held, np.array([5, 0, 0]), np.array([5, 0, 0]), np.array([0, 36])
    )
    assert np.isnan(empty).all()


def test_start_flags_mark_late_failed_and_no_usual_season() -> None:
    onsets = np.array([[100, 121, NO_DATE, 140], [100, 120, 100, 100]], dtype=np.int16)
    edges = np.array([[0, 0, 0, 0], [0, 0, NO_SEASON, 0]], dtype=np.uint8)
    usual = np.array([100.0, 100.0, 100.0, np.nan])
    flags = seasons.start_flags(onsets, edges, usual)
    assert flags.tolist() == [
        [seasons.ON_TIME, seasons.LATE, seasons.FAILED, seasons.NO_USUAL],
        [seasons.ON_TIME, seasons.ON_TIME, seasons.FAILED, seasons.NO_USUAL],
    ]


def test_cells_near_the_sea_or_with_a_narrow_range_are_flagged() -> None:
    has = np.ones((3, 12), dtype=bool)
    has[:, 0] = False  # the sea along the west edge
    spread = np.full((3, 12), 10.0)
    spread[1, 11] = 4.0  # a lake shore far from the sea
    flags = seasons.near_water(has, spread)
    assert (flags[:, 0] == 0).all()
    assert (flags[:, 1:5] == seasons.NEAR_SEA).all()
    assert (flags[:, 5:11] == 0).all()
    assert flags[1, 11] == seasons.NARROW_RANGE
    assert (seasons.near_water(np.ones((2, 2), dtype=bool), np.full((2, 2), 9.0)) == 0).all()


def test_a_row_window_comes_from_its_shares_else_from_the_calendar() -> None:
    sowing, cycle = np.array([100.0]), np.array([100.0])
    start, days = np.array([40.0]), np.array([50.0])
    own = LossRow("sorghum", "heat", "exp_dd", 32.5, (0.5, 0.9))
    heat = LossRow("maize", "heat", "exp_dd", 30.0, None)
    drought = LossRow("maize", "drought", "ky_shortfall", None, None)
    assert [v[0] for v in seasons.windows(own, sowing, cycle, start, days)] == [150, 190]
    assert [v[0] for v in seasons.windows(heat, sowing, cycle, start, days)] == [140, 190]
    assert [v[0] for v in seasons.windows(drought, sowing, cycle, start, days)] == [100, 200]


def test_a_day_window_is_cut_at_the_end_of_the_cycle() -> None:
    sowing = np.array([100.0, 100.0, 100.0, 100.0])
    cycle = np.array([90.0, 150.0, 200.0, np.nan])
    capped = LossRow("maize", "heat", "exp_dd", 30.0, None, (0.0, 150.0))
    first, end = seasons.windows(capped, sowing, cycle, sowing, sowing)
    assert first.tolist() == [100, 100, 100, 100]
    assert end[:3].tolist() == [190, 250, 250]
    assert np.isnan(end[3])
    late = LossRow("maize", "heat", "exp_dd", 30.0, None, (120.0, 30.0))
    first, end = seasons.windows(late, sowing[:1], cycle[:1], sowing[:1], sowing[:1])
    assert (first[0], end[0]) == (220, 220)  # starts after maturity: empty


def test_day_windows_are_read_and_checked() -> None:
    head = "commodity,hazard,form,metric_base_c,window_start_frac,window_end_frac,"
    head += "window_start_days,window_length_days\n"
    rows = validity.parse_rows(head + "maize,heat,exp_dd,30,,,0,150\n")
    assert rows[0].day_window == (0.0, 150.0)
    assert rows[0].window is None
    for ends, message in [
        (",,0,", "needs both"),
        (",,0,0", "0 < length <= 365"),
        (",,0,400", "0 < length <= 365"),
        (",,0.5,150", "whole days"),
        ("0,1,0,150", "not both"),
    ]:
        with pytest.raises(ValueError, match=message):
            validity.parse_rows(head + f"maize,heat,exp_dd,30,{ends}\n")


def test_loss_rows_give_bases_windows_and_only_computed_forms() -> None:
    rows = validity.parse_rows(ROWS_TEXT)
    maize_heat = validity.row_for(rows, "maize", "heat")
    assert maize_heat == LossRow("maize", "heat", "exp_dd", 10.0, (0.5, 0.9))
    assert validity.row_for(rows, "sorghum", "heat") == LossRow(
        "sorghum", "heat", "exp_dd", 10.0, None
    )
    assert validity.row_for(rows, "cowpea", "heat") is None
    assert validity.row_for(rows, "bambara_groundnut", "drought") is None


@pytest.mark.parametrize(
    ("ends", "message"),
    [(",0.9", "needs both"), ("0.9,0.5", "0 <= start < end <= 1"), ("x,0.9", "not a number")],
)
def test_a_bad_window_is_refused(ends: str, message: str) -> None:
    text = "commodity,hazard,form,metric_base_c,window_start_frac,window_end_frac\n"
    with pytest.raises(ValueError, match=message):
        validity.parse_rows(text + f"maize,heat,exp_dd,30,{ends}\n")


def test_the_two_slope_heat_form_is_computed() -> None:
    assert LossRow("groundnut", "heat", "exp_dd_two_slope", 30.0, (0.0, 1.0)).computed
    assert not LossRow("groundnut", "drought", "exp_dd_two_slope", None, None).computed


def test_a_row_split_by_an_undoubled_quote_is_refused(tmp_path: Path) -> None:
    broken = ROWS_TEXT.replace(",test,0.5,0.9", ',"test, Pete: "a, b"",0.5,0.9')
    with pytest.raises(ValueError, match=r"line 3 .* fields where the header has 13"):
        validity.write_snapshot(broken, tmp_path, repository="r", commit="c")


def test_the_snapshot_keeps_window_columns_when_the_table_has_them(tmp_path: Path) -> None:
    path = validity.write_snapshot(ROWS_TEXT, tmp_path, repository="r", commit="c")
    header = path.read_text(encoding="utf-8").splitlines()[0].split(",")
    assert header[-2:] == list(validity.WINDOW_COLUMNS[:2])  # day columns absent here
    assert validity.parse_rows(path.read_text(encoding="utf-8"))[1].window == (0.5, 0.9)


@pytest.fixture
def methods(monkeypatch: pytest.MonkeyPatch) -> tuple[CycleMethod, ...]:
    """The calendar tests' three crops, in the calendar and in this stage."""
    monkeypatch.setattr(season_calendar, "load_methods", lambda: METHODS)
    monkeypatch.setattr(seasons, "load_methods", lambda: METHODS)
    monkeypatch.setattr(season_calendar, "FIT_PAST_END", 15)
    return METHODS


@pytest.fixture
def rows(monkeypatch: pytest.MonkeyPatch) -> tuple[LossRow, ...]:
    parsed = validity.parse_rows(ROWS_TEXT)
    monkeypatch.setattr(validity, "load_rows", lambda: parsed)
    monkeypatch.setattr(validity, "load_table", lambda: validity.parse_table(ROWS_TEXT))
    monkeypatch.setattr(validity, "snapshot_source", lambda: {"commit": "abc"})
    return parsed


def _seasons(make_run: MakeRun, root: Path) -> tuple[dict[str, object], xr.Dataset]:
    cfg = _seasonal_run(make_run)
    _build(cfg, root)
    out = root / "seasons"
    out.mkdir()
    details = seasons.build(
        cfg,
        {"calendar": root / "calendar", "onset": root / "onset", "dekads": root / "dekads"},
        out,
    )
    opened: xr.Dataset = xr.open_zarr(out / seasons.STORE, mask_and_scale=True)
    return dict(details), opened


@pytest.mark.crop_table
def test_the_stage_sums_each_crops_windows_by_year(
    make_run: MakeRun,
    tmp_path: Path,
    methods: tuple[CycleMethod, ...],
    rows: tuple[LossRow, ...],
) -> None:
    details, out = _seasons(make_run, tmp_path)
    assert out.sizes == {"crop": 3, "season": 2, "year": 5, "lat": 10, "lon": 12}
    maize, sorghum, cowpea = 0, 1, 2
    # The one-season column: a 100-day maize cycle; 15 degree days a day above 10 degC.
    # Heat over 0.5 to 0.9 of the cycle: about 40 days in whole dekads, so 450 to 750.
    heat = out.heat_degree_days.values[maize, 0, :, :, 0]
    assert np.isfinite(heat).all()
    assert ((heat >= 450) & (heat <= 750)).all()
    # Sorghum has no window of its own: the calendar's heat window.
    assert np.isfinite(out.heat_degree_days.values[sorghum, 0, :, :, 0]).all()
    # Cowpea's heat row is deferred, and no crop but maize has a drought row here.
    assert np.isnan(out.heat_degree_days.values[cowpea]).all()
    assert np.isnan(out.drought_rain.values[sorghum]).all()
    rain = out.drought_rain.values[maize, 0, :, :, 0]
    assert (rain > 500).all()
    beyond = out.heat_beyond_valid_range.values[maize, 0, :, :, 0]
    assert set(np.unique(beyond)) <= {validity.WITHIN, ABOVE}
    assert (beyond[heat > 500] == ABOVE).all()
    assert (out.heat_beyond_valid_range.values[cowpea] == NOT_STATED).all()
    # Season years 2016 to 2020: the first and last year of the run are left out.
    # No season in the dry east.
    assert (out.heat_beyond_valid_range.values[maize, :, :, :6, 8] == NO_SEASON_FLAG).all()
    assert (out.start_flag.values[:, :, :6, 8] == seasons.NO_USUAL).all()
    assert (out.start_flag.values[0, :, :, 0] != seasons.NO_USUAL).all()
    assert out.tmin_near_water.dims == ("lat", "lon")
    assert details["evidence_commit"] == "abc"
    loss_rows = details["loss_rows"]
    assert isinstance(loss_rows, dict)
    assert loss_rows["sorghum"]["heat"]["window"] == "calendar heat window"
    assert loss_rows["maize"]["drought"]["window"] == "whole cycle"
    assert loss_rows["cowpea"]["heat"] is None


@pytest.mark.crop_table
def test_the_stage_refuses_a_heat_base_the_cube_lacks(
    make_run: MakeRun,
    tmp_path: Path,
    methods: tuple[CycleMethod, ...],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = ROWS_TEXT.replace("maize,heat,exp_dd,dd,10", "maize,heat,exp_dd,dd,32.5")
    monkeypatch.setattr(validity, "load_rows", lambda: validity.parse_rows(text))
    monkeypatch.setattr(validity, "load_table", lambda: validity.parse_table(text))
    with pytest.raises(CheckFailedError, match=r"\[32.5\]"):
        _seasons(make_run, tmp_path)


def test_window_sums_take_a_window_per_year() -> None:
    values = np.ones((72, 2))
    held = np.ones_like(values, dtype=bool)
    start = np.array([[0, 2], [5, 2]])
    stop = np.array([[3, 4], [9, 4]])
    sums = seasons.window_sums(values, held, start, stop, np.array([0, 36]))
    assert sums.tolist() == [[3.0, 2.0], [4.0, 2.0]]
