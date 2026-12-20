import hashlib
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards import acquire, dekad_cube, onset, season_calendar, tmax_offset
from cc4a_hazards.config import CycleZones, RiceCalendar, RunConfig
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.grid import Grid
from cc4a_hazards.onset import NO_DATE, day_of_year
from cc4a_hazards.season_calendar import (
    CONCERN_MIN,
    CONCERN_SUM,
    DEFAULT,
    PHOTOPERIOD,
    SOURCE_NAMES,
    THERMAL,
    THERMAL_PAST,
    CycleMethod,
    concern_days,
    daily_rate,
    heat_offsets,
    load_methods,
    photoperiod_days,
    pick_class,
    thermal_days,
    usual_dates,
)
from tests import synthetic
from tests.conftest import MakeRun


def test_the_usual_onset_is_the_median_of_the_years_that_had_one() -> None:
    onsets = np.array([[90, 80], [100, NO_DATE], [NO_DATE, NO_DATE], [140, NO_DATE]], np.int16)
    ends = np.where(onsets == NO_DATE, NO_DATE, onsets + 60).astype(np.int16)
    first, last, years = usual_dates(onsets, ends, min_years=2)
    assert first[0] == 100
    assert last[0] == 160
    assert years.tolist() == [3, 1]
    # One year with an onset is too few: the season has no usual dates.
    assert np.isnan(first[1])
    assert np.isnan(last[1])


def test_a_dekad_total_is_spread_evenly_over_its_days() -> None:
    totals = np.arange(36, dtype=np.float64)[:, None] * 10
    days = np.full((36, 1), 10.0)
    days[2] = 0
    rate = daily_rate(totals, days)
    assert rate.shape == (365, 1)
    assert rate[0, 0] == 0
    assert rate[10, 0] == 1
    assert np.isnan(rate[25, 0])  # the third dekad of January had no data
    assert rate[31, 0] == 3  # 1 February opens the fourth dekad
    assert rate[364, 0] == 35


def test_thermal_days_count_until_the_total_is_reached() -> None:
    rate = np.empty((365, 4), dtype=np.float32)
    rate[:, 0], rate[:, 1], rate[:, 2], rate[:, 3] = 15, 7.5, 15, 0
    start = np.array([100.0, 100.0, 300.0, 100.0])
    got = thermal_days(rate, start, 1500)
    # A warm cell takes 100 days, a cool one twice as long; a cycle may cross 1 January;
    # a cell too cold to add any degree days has no cycle.
    assert got.tolist() == [100, 200, 100, NO_DATE]
    assert thermal_days(rate, np.array([np.nan, -10.0, 465.0, 0.0]), 1500).tolist()[:3] == [
        NO_DATE,
        200,
        100,
    ]


def test_thermal_days_follow_the_season_the_crop_grows_in() -> None:
    rate = np.full((365, 1), 5, dtype=np.float32)
    rate[180:, 0] = 20
    # Sown on day 150: 30 cool days give 150 degree days, the other 1350 take 68 warm days.
    assert thermal_days(rate, np.array([150.0]), 1500).tolist() == [98]


def test_a_cell_gets_the_longest_class_that_fits_its_rains() -> None:
    lengths = np.array(
        [[80.0, 80.0, 80.0, 80.0, np.nan], [100.0, 100.0, 100.0, 100.0, np.nan], [120.0] * 5]
    )
    room = np.array([130.0, 100.0, 60.0, np.nan, 130.0])
    days, number, fits = pick_class(lengths, room)
    # Long rains take the longest class; a class that matures on the last day fits; where
    # none fits, or the end of the rains is unknown, the shortest is taken and marked;
    # a class that does not mature within a year is passed over.
    assert days.tolist() == [120, 100, 80, 80, 120]
    assert number.tolist() == [3, 2, 1, 1, 3]
    assert fits.tolist() == [True, True, False, False, True]
    none, zero, unfit = pick_class(np.full((2, 1), np.nan), np.array([100.0]))
    assert np.isnan(none[0])
    assert (zero[0], unfit[0]) == (0, False)


def test_the_photoperiod_rule_shortens_a_late_sown_crop() -> None:
    onset_day = np.array([150.0, 180.0, 250.0])
    got = photoperiod_days(onset_day, np.full(3, 280.0))
    # Flowering 10 days before the end of the rains, maturity 32 days after it. Sown 30
    # days later, the crop is 30 days shorter. Sown very late, it still has 60 days to flower.
    assert got.tolist() == [152, 122, 92]


def test_concern_durations_give_a_length_and_say_how() -> None:
    # Stand-in table: maize 60 to 85 days, cowpea from 60 days with no upper end.
    assert concern_days("maize") == (72, CONCERN_SUM)
    assert concern_days("cowpea") == (60, CONCERN_MIN)
    assert concern_days("pigeon_pea") == (None, DEFAULT)


def test_the_heat_window_keeps_its_share_of_the_season() -> None:
    start, days = heat_offsets("maize", np.array([75.0, 150.0, np.nan]))
    # Stand-in: a 72.5-day crop (60 to 85) whose window starts 24 to 34 days after sowing
    # and lasts 24 to 34 days (29 of 72.5), so 30 and 30 at 75 days, twice that at 150.
    assert start[:2].tolist() == [30, 60]
    assert days[:2].tolist() == [30, 60]
    assert np.isnan(start[2])
    whole_start, whole_days = heat_offsets("potato", np.array([98.0]))
    assert (whole_start[0], whole_days[0]) == (0, 98)


def test_the_methods_table_names_known_crops_and_a_maize_thermal_time() -> None:
    methods = {m.crop: m for m in load_methods()}
    maize = methods["maize"]
    assert (maize.base_c, maize.upper_c) == (8, 30)
    assert maize.classes == ("extra_early", "early", "intermediate", "late")
    assert len(maize.thermal_times) == 4
    assert list(maize.thermal_times) == sorted(maize.thermal_times)
    assert methods["common_bean"].thermal_times == ()
    assert methods["sorghum"].method == "photoperiod"
    for crop in methods:
        concern_days(crop)  # every crop is in the crop temperature table


METHODS = (
    CycleMethod(
        "maize", "thermal", 10.0, 30.0, ("short", "medium", "long"), (1200, 1500, 1800), None
    ),
    CycleMethod("sorghum", "photoperiod", None, None, (), (), 95),
    CycleMethod("cowpea", "fixed", None, None, (), (), None),
)


@pytest.fixture
def methods(monkeypatch: pytest.MonkeyPatch) -> tuple[CycleMethod, ...]:
    """Three crops with fixed parameters, so the tests do not move with the shipped table."""
    monkeypatch.setattr(season_calendar, "load_methods", lambda: METHODS)
    monkeypatch.setattr(season_calendar, "FIT_PAST_END", 15)
    return METHODS


def _seasonal_run(make_run: MakeRun, **changes: object) -> RunConfig:
    """Seven years with one rainy season in the west, two in the middle and none in the east.

    Days run from 20 to 30 degC, so maize gains 15 degree days a day.
    """
    dates = np.arange("2015-01-01", "2022-01-01", dtype="datetime64[D]")
    shape = (dates.size, synthetic.NROWS, synthetic.NCOLS)
    doy = day_of_year(dates)
    rng = np.random.default_rng(1)

    def rain(wet: list[tuple[int, int]]) -> np.ndarray:
        values = rng.uniform(0, 0.5, dates.size)
        for first, last in wet:
            values[(doy >= first) & (doy <= last)] += 8.0
        return (values * 10).astype(np.int16)

    rainfall = np.zeros(shape, dtype=np.int16)
    rainfall[:, :, :7] = rain([(100, 199)])[:, None, None]
    rainfall[:, :, 7:12] = rain([(70, 140), (285, 345)])[:, None, None]
    rainfall[:, synthetic.ocean()] = synthetic.RAIN_FILL
    tmax = np.full(shape, 300, dtype=np.int16)
    tmin = np.full(shape, 200, dtype=np.int16)
    tmax[:, synthetic.ocean()] = synthetic.TMAX_FILL
    tmin[:, synthetic.ocean()] = synthetic.TMAX_FILL
    settings: dict[str, object] = {
        "first_year": 2015,
        "last_year": 2021,
        "degree_day_bases_c": [10, 30],
    }
    settings.update(changes)
    return make_run(
        rainfall=synthetic.SourceSpec("precip", "mm", synthetic.RAIN_FILL, rainfall, dates=dates),
        tmax=synthetic.SourceSpec(
            "Tmax", "degC", synthetic.TMAX_FILL, tmax, dates=dates, extra={"Tmin": tmin}
        ),
        **settings,
    )


def _build(cfg: RunConfig, root: Path) -> tuple[dict[str, object], xr.Dataset]:
    names = ("daily", "tmin", "offset", "dekads", "onset", "calendar")
    daily, nights, offset, dekads, seasons, out = (root / name for name in names)
    for directory in (daily, nights, offset, dekads, seasons, out):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    acquire.build_tmin(cfg, {"acquire": daily}, nights)
    tmax_offset.build(cfg, {"acquire": daily}, offset)
    dekad_cube.build(cfg, {"acquire": daily, "acquire-tmin": nights, "tmax-offset": offset}, dekads)
    onset.build(cfg, {"acquire": daily}, seasons)
    details = season_calendar.build(cfg, {"onset": seasons, "dekads": dekads}, out)
    opened: xr.Dataset = xr.open_zarr(out / season_calendar.STORE, mask_and_scale=False)
    return dict(details), opened


def test_the_stage_writes_a_calendar_without_a_year_axis(
    make_run: MakeRun, tmp_path: Path, methods: tuple[CycleMethod, ...]
) -> None:
    details, cal = _build(_seasonal_run(make_run), tmp_path)
    assert cal.sizes == {"crop": len(methods), "season": 2, "lat": 10, "lon": 12}
    crops = cal.crop.attrs["flag_meanings"].split()
    maize, sorghum = crops.index("maize"), crops.index("sorghum")
    # The run's box covers source columns 6 to 17: 1 one-season column, 5 two, the rest dry.
    assert (cal.seasons.values[:, 0] == 1).all()
    assert (cal.seasons.values[:, 1:6] == 2).all()
    assert (cal.seasons.values[:6, 6:] == 0).all()
    assert (np.abs(cal.onset.values[0, :, 0] - 100) <= 1).all()
    assert (np.abs(cal.onset.values[1, :, 2] - 285) <= 3).all()
    assert (cal.onset.values[1, :, 0] == NO_DATE).all()
    # Outside West Africa sowing is on the usual onset.
    assert (cal.sowing.values == cal.onset.values).all()
    assert (cal.weight.values[0, :, 0] == 100).all()
    assert (cal.weight.values[:, :, 2] == 50).all()
    assert (cal.weight.values[:, :6, 8] == 0).all()
    assert (cal.years_with_onset.values[0, :, 0] == 5).all()
    # Degree days add up at 15 a day, so the classes take 80, 100 and 120 days. A season
    # of 100 days has room for the middle one; a season of 70 days for the short one; in
    # a season of 60 days none fits, and the short one is taken and marked.
    assert (cal.cycle_days.values[maize, 0, :, 0] == 100).all()
    assert (cal.cycle_class.values[maize, 0, :, 0] == 2).all()
    assert (cal.cycle_source.values[maize, 0, :, 0] == THERMAL).all()
    assert (cal.cycle_days.values[maize, :, :, 2] == 80).all()
    assert (cal.cycle_class.values[maize, :, :, 2] == 1).all()
    assert (cal.cycle_source.values[maize, 0, :, 2] == THERMAL).all()
    assert (cal.cycle_source.values[maize, 1, :, 2] == THERMAL_PAST).all()
    assert (cal.cycle_class.values[sorghum] == 0).all()
    assert "maize: 1 short, 2 medium, 3 long" in cal.cycle_class.attrs["classes"]
    assert (cal.cycle_days.values[maize, 1, :, 0] == NO_DATE).all()
    # Stand-in table: the window starts at 29/72.5 of the cycle and lasts 29/72.5 of it.
    assert (cal.heat_start.values[maize, 0, :, 0] == 40).all()
    assert (cal.heat_days.values[maize, 0, :, 0] == 40).all()
    # Outside West Africa sorghum falls back to the table's durations (84 to 119 days).
    assert (cal.cycle_days.values[sorghum, 0, :, 0] == 102).all()
    assert (cal.cycle_source.values[sorghum, 0, :, 0] == CONCERN_SUM).all()
    assert cal.cycle_source.attrs["flag_meanings"].split() == list(SOURCE_NAMES)
    crops_report = details["crops"]
    assert isinstance(crops_report, dict)
    # One column of cells has the 100-day season, five have the 70-day one.
    assert crops_report["maize"]["median_days"] == 80
    assert set(crops_report["maize"]["cells_by_source"]) == {"thermal_time"}
    assert set(crops_report["maize"]["cells_by_class"]) == {"short", "medium", "long"}
    assert crops_report["maize"]["cells_by_class"]["long"] == 0


def test_the_photoperiod_rule_applies_in_the_west_african_savanna(
    make_run: MakeRun,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    methods: tuple[CycleMethod, ...],
) -> None:
    monkeypatch.setattr(season_calendar, "WEST_AFRICA", (30.0, 40.0, -5.0, 5.0))
    _, cal = _build(_seasonal_run(make_run), tmp_path)
    crops = cal.crop.attrs["flag_meanings"].split()
    sorghum = crops.index("sorghum")
    # One season of about 890 mm from day 100 to 199, sown 15 days after the onset:
    # flowering near day 189, maturity 32 days later, so about 106 days from sowing, with
    # the heat window from flowering to maturity.
    assert (cal.sowing.values[0, :, 0] == cal.onset.values[0, :, 0] + 15).all()
    days = cal.cycle_days.values[sorghum, 0, :, 0]
    assert (np.abs(days - 106) <= 3).all()
    assert (cal.cycle_source.values[sorghum, 0, :, 0] == PHOTOPERIOD).all()
    assert (cal.heat_days.values[sorghum, 0, :, 0] == 32).all()
    assert (cal.heat_start.values[sorghum, 0, :, 0] == days - 32).all()
    # The rule and the delay are for places with one rainy season.
    assert (cal.sowing.values[:, :, 2] == cal.onset.values[:, :, 2]).all()
    assert (cal.cycle_source.values[sorghum, 0, :, 2] == CONCERN_SUM).all()


def test_the_sahel_length_is_cut_short_by_the_same_allowance_as_the_classes(
    make_run: MakeRun,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    methods: tuple[CycleMethod, ...],
) -> None:
    monkeypatch.setattr(season_calendar, "WEST_AFRICA", (30.0, 40.0, -5.0, 5.0))
    monkeypatch.setattr(season_calendar, "SAHEL_BELOW_MM", 2000.0)
    monkeypatch.setattr(season_calendar, "FIT_PAST_END", 0)
    _, cal = _build(_seasonal_run(make_run), tmp_path)
    sorghum = cal.crop.attrs["flag_meanings"].split().index("sorghum")
    # Sown 15 days after an onset near day 100, with the rains ending near day 199 and no
    # days allowed after them: about 84 of the 95 days are left.
    days = cal.cycle_days.values[sorghum, 0, :, 0]
    room = cal.cessation.values[0, :, 0] - cal.sowing.values[0, :, 0]
    assert (days == room).all()
    assert (np.abs(days - 84) <= 3).all()
    assert (cal.cycle_source.values[sorghum, 0, :, 0] == season_calendar.SAHEL_FIXED).all()


def test_above_the_savanna_the_concern_length_is_kept_and_marked(
    make_run: MakeRun,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    methods: tuple[CycleMethod, ...],
) -> None:
    monkeypatch.setattr(season_calendar, "WEST_AFRICA", (30.0, 40.0, -5.0, 5.0))
    monkeypatch.setattr(season_calendar, "SAHEL_BELOW_MM", 100.0)
    monkeypatch.setattr(season_calendar, "SAVANNA_BELOW_MM", 500.0)
    _, cal = _build(_seasonal_run(make_run), tmp_path)
    sorghum = cal.crop.attrs["flag_meanings"].split().index("sorghum")
    # About 890 mm, above the savanna band: the table's 102 days, marked as the wet savanna.
    assert (cal.cycle_days.values[sorghum, 0, :, 0] == 102).all()
    assert (cal.cycle_source.values[sorghum, 0, :, 0] == season_calendar.WET_SAVANNA_FIXED).all()
    # Two-season cells are outside the West African rules and keep their own source.
    assert (cal.cycle_source.values[sorghum, 0, :, 2] == CONCERN_SUM).all()


def test_a_cube_without_the_degree_days_it_needs_is_refused(
    make_run: MakeRun, tmp_path: Path
) -> None:
    # Maize is counted above 8 degC (decision 0023).
    cfg = _seasonal_run(make_run, degree_day_bases_c=[10, 30])
    with pytest.raises(CheckFailedError, match=r"no degree days above \[8.0\] degC"):
        _build(cfg, tmp_path)


def _zone_inputs(data_dir: Path) -> dict[str, str]:
    """A zone grid with zone 3 in the western half and 6 in the eastern, and a table."""
    inputs = data_dir / "inputs"
    inputs.mkdir(exist_ok=True)
    codes = np.full((synthetic.NROWS, synthetic.NCOLS), 6, dtype=np.uint8)
    codes[:, : synthetic.NCOLS // 2] = 3
    grid = inputs / "zones.npz"
    np.savez_compressed(
        grid,
        codes=codes,
        west=np.array(synthetic.WEST),
        north=np.array(synthetic.NORTH),
        res=np.array(synthetic.RES),
    )
    table = inputs / "zones.csv"
    table.write_text(
        "crop,zone,zone_name,median_days,season_sites,datasets,passes\n"
        "cowpea,0,all,100,40,6,1\n"
        "cowpea,3,Aw,80,20,3,1\n"
        "cowpea,6,BSh,140,12,1,0\n",
        encoding="utf-8",
    )
    return {
        "table": table.name,
        "table_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
        "grid": grid.name,
        "grid_sha256": hashlib.sha256(grid.read_bytes()).hexdigest(),
    }


def test_fixed_days_crops_take_the_trial_median_of_their_zone(
    make_run: MakeRun, data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gapped = (*METHODS[:2], CycleMethod("cowpea", "fixed", None, None, (), (), None, 7.0))
    monkeypatch.setattr(season_calendar, "load_methods", lambda: gapped)
    cfg = _seasonal_run(make_run, cycle_zones=_zone_inputs(data_dir))
    details, cal = _build(cfg, tmp_path)
    cowpea = cal.crop.attrs["flag_meanings"].split().index("cowpea")
    cycle = cal.cycle_days.values[cowpea, 0]
    source = cal.cycle_source.values[cowpea, 0]
    has = cal.seasons.values > 0
    # The run's box starts at source column 6. Zone 3 (passes the rule) runs to the middle
    # of the source grid, zone 6 (fails it, so the African median) from there.
    split = synthetic.NCOLS // 2 - 6
    west, east = has.copy(), has.copy()
    west[:, split:] = False
    east[:, :split] = False
    assert (cycle[west] == 80 - 7).all()
    assert (source[west] == season_calendar.TRIAL_ZONE).all()
    assert (cycle[east] == 100 - 7).all()
    assert (source[east] == season_calendar.TRIAL_AFRICA).all()
    crops = details["crops"]
    assert isinstance(crops, dict)
    assert crops["cowpea"]["cells_by_source"] == {
        "trial_zone": int(west.sum()),
        "trial_africa": int(east.sum()),
    }
    zones_detail = details["cycle_zones"]
    assert isinstance(zones_detail, dict)
    assert zones_detail["zones"] == "from the grid file"


def test_a_zone_that_passes_the_rule_gives_its_own_median(data_dir: Path) -> None:
    fix = CycleZones.model_validate(_zone_inputs(data_dir))
    grid = Grid.from_bbox(
        synthetic.WEST, synthetic.NORTH - 2, synthetic.WEST + 3, synthetic.NORTH, synthetic.RES
    )
    zones = season_calendar.load_cycle_zones(fix, grid)
    assert zones.codes is not None
    assert zones.codes.shape == (4, 6)
    assert (zones.codes == 3).all()
    assert zones.medians["cowpea"][3] == 80
    assert np.isnan(zones.medians["cowpea"][6])
    assert zones.africa == {"cowpea": 100.0}


def test_a_changed_zone_input_or_a_box_off_its_grid_is_refused(data_dir: Path) -> None:
    fix = CycleZones.model_validate(_zone_inputs(data_dir))
    off = Grid(
        res=synthetic.RES,
        west=synthetic.WEST + 0.25,
        north=synthetic.NORTH - 0.25,
        ncols=6,
        nrows=4,
    )
    with pytest.raises(CheckFailedError, match="grid lines"):
        season_calendar.load_cycle_zones(fix, off)
    table = data_dir / "inputs" / fix.table
    table.write_text(table.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    grid = Grid.from_bbox(
        synthetic.WEST, synthetic.NORTH - 2, synthetic.WEST + 3, synthetic.NORTH, 0.5
    )
    with pytest.raises(CheckFailedError, match="SHA-256"):
        season_calendar.load_cycle_zones(fix, grid)


def test_without_a_grid_the_zones_are_warmth_bands_from_the_cube(
    make_run: MakeRun, data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gapped = (*METHODS[:2], CycleMethod("cowpea", "fixed", None, None, (), (), None, 7.0))
    monkeypatch.setattr(season_calendar, "load_methods", lambda: gapped)
    inputs = data_dir / "inputs"
    inputs.mkdir(exist_ok=True)
    table = inputs / "warmth.csv"
    table.write_text(
        "crop,zone,zone_name,median_days,season_sites,datasets,passes\n"
        "cowpea,0,all,100,40,6,1\n"
        "cowpea,4,25 C or more,90,30,5,1\n",
        encoding="utf-8",
    )
    zones = {
        "table": table.name,
        "table_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
        "first_year": 2016,
        "last_year": 2020,
    }
    # Days of 20 to 30 degC: 25 degC a day above 0 degC, a little more over the mean year
    # of 2016 to 2020 (two leap years): band 4, above 25 degC.
    cfg = _seasonal_run(make_run, cycle_zones=zones, degree_day_bases_c=[0, 10, 30])
    details, cal = _build(cfg, tmp_path)
    cowpea = cal.crop.attrs["flag_meanings"].split().index("cowpea")
    has = cal.seasons.values > 0
    assert (cal.cycle_days.values[cowpea, 0][has] == 90 - 7).all()
    assert (cal.cycle_source.values[cowpea, 0][has] == season_calendar.TRIAL_ZONE).all()
    zones_detail = details["cycle_zones"]
    assert isinstance(zones_detail, dict)
    assert "warmth bands" in str(zones_detail["zones"])


def test_warmth_bands_need_degree_days_above_zero(
    make_run: MakeRun, data_dir: Path, tmp_path: Path, methods: tuple[CycleMethod, ...]
) -> None:
    inputs = data_dir / "inputs"
    inputs.mkdir(exist_ok=True)
    table = inputs / "warmth.csv"
    table.write_text(
        "crop,zone,zone_name,median_days,season_sites,datasets,passes\ncowpea,0,all,100,40,6,1\n",
        encoding="utf-8",
    )
    zones = {
        "table": table.name,
        "table_sha256": hashlib.sha256(table.read_bytes()).hexdigest(),
        "first_year": 2016,
        "last_year": 2020,
    }
    with pytest.raises(CheckFailedError, match=r"above 0\.0 degC"):
        _build(_seasonal_run(make_run, cycle_zones=zones), tmp_path)


def _rice_units(data_dir: Path, *, seasons: list[tuple[int, int, int]]) -> dict[str, object]:
    """RiceAtlas units over the source grid: unit 7 from source row 7 down, none above.

    Source row 6 is the top row of the run's box (north 2, at 0.5 degrees from 5).

    ``seasons`` gives, for each RiceAtlas season of unit 7, its planting peak (day of the
    year, from 1), ``MATURITY`` and seedling age.
    """
    inputs = data_dir / "inputs"
    inputs.mkdir(exist_ok=True)
    unit = np.full((synthetic.NROWS, synthetic.NCOLS), 7, dtype=np.uint16)
    unit[:7] = 0
    per_season = np.zeros((2, 3, 3))
    for k, values in enumerate(seasons):
        per_season[1, k] = values
    path = inputs / "rice.npz"
    np.savez_compressed(
        path,
        unit=unit,
        west=np.array(synthetic.WEST),
        north=np.array(synthetic.NORTH),
        step=np.array(synthetic.RES),
        objectid=np.array([3, 7], dtype=np.int32),
        plant_pk=per_season[:, :, 0],
        maturity=per_season[:, :, 1],
        seed_age=per_season[:, :, 2],
    )
    return {"units": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def test_rice_takes_the_riceatlas_season_that_matches_its_sowing(
    make_run: MakeRun, data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rice_method = CycleMethod("rice", "fixed", None, None, (), (), None, 7.0)
    monkeypatch.setattr(season_calendar, "load_methods", lambda: (*METHODS, rice_method))
    # Season 1 is planted on day 101 (100 after 1 January); season 2 is transplanted on
    # day 286 (285 after 1 January) with 20-day-old seedlings. MATURITY is time in the
    # field, so the seedling age moves neither the day nor the length (decision 0033).
    fix = _rice_units(data_dir, seasons=[(101, 130, -1), (286, 160, 20)])
    cfg = _seasonal_run(make_run, rice_calendar={**fix, "match_days": 10})
    details, cal = _build(cfg, tmp_path)
    rice = cal.crop.attrs["flag_meanings"].split().index("rice")
    cycle, source = cal.cycle_days.values[rice], cal.cycle_source.values[rice]
    fallback, code = concern_days("rice")
    assert fallback is not None
    # One-season column (onset near day 100): season 1, less the 7-day harvest gap.
    assert (cycle[0, 1:, 0] == 130 - 7).all()
    assert (source[0, 1:, 0] == season_calendar.RICEATLAS).all()
    # Two-season columns: the second rains (onset near 285) match the transplanted season,
    # whose 20 days in the nursery are not taken off.
    assert (cycle[1, 1:, 1:6] == 160 - 7).all()
    assert (source[1, 1:, 1:6] == season_calendar.RICEATLAS).all()
    # The first rains (onset near day 70) match neither season, and the top row has no
    # unit: both keep the rule they had.
    assert (source[0, 1:, 1:6] == code).all()
    assert (cycle[0, 1:, 1:6] == fallback).all()
    assert (source[:, 0] != season_calendar.RICEATLAS).all()
    report = details["rice_calendar"]
    assert isinstance(report, dict)
    assert report["match_days"] == 10
    crops = details["crops"]
    assert isinstance(crops, dict)
    assert crops["rice"]["cells_by_source"]["riceatlas"] == cal.sizes["lat"] - 1


def test_the_riceatlas_match_goes_round_the_end_of_the_year(data_dir: Path) -> None:
    fix = RiceCalendar.model_validate(_rice_units(data_dir, seasons=[(5, 120, 0), (200, 150, 0)]))
    grid = Grid.from_bbox(
        synthetic.WEST, synthetic.NORTH - 5, synthetic.WEST + 3, synthetic.NORTH, synthetic.RES
    )
    rice = season_calendar.load_rice_units(fix, grid)
    assert rice.unit.shape == (10, 6)
    assert (rice.unit[:7] == 0).all()
    assert (rice.unit[7:] == 7).all()
    units = np.array([7, 7, 7, 0], dtype=np.uint16)
    sown = np.array([360.0, 190.0, 100.0, 360.0])
    days, matched = season_calendar.riceatlas_days(rice, units, sown, 10)
    # Day 5 is day 4 after 1 January, 9 days after day 360; day 190 is 9 before 199.
    assert matched.tolist() == [True, True, False, False]
    assert days[:2].tolist() == [120, 150]
    assert np.isnan(days[2:]).all()


def test_the_seedling_age_does_not_shorten_a_riceatlas_season(data_dir: Path) -> None:
    # Niger's irrigated wet season: planted (transplanted) on day 166, MATURITY 92 days,
    # 42-day-old seedlings. Time in the field is the 92 days, not 50.
    fix = RiceCalendar.model_validate(_rice_units(data_dir, seasons=[(166, 92, 42)]))
    grid = Grid.from_bbox(
        synthetic.WEST, synthetic.NORTH - 5, synthetic.WEST + 3, synthetic.NORTH, synthetic.RES
    )
    rice = season_calendar.load_rice_units(fix, grid)
    days, matched = season_calendar.riceatlas_days(
        rice, np.array([7], dtype=np.uint16), np.array([165.0]), 0
    )
    assert matched.tolist() == [True]
    assert days.tolist() == [92]


def test_a_changed_riceatlas_input_is_refused(data_dir: Path) -> None:
    fix = RiceCalendar.model_validate(_rice_units(data_dir, seasons=[(5, 120, 0)]))
    grid = Grid.from_bbox(
        synthetic.WEST, synthetic.NORTH - 2, synthetic.WEST + 3, synthetic.NORTH, synthetic.RES
    )
    (data_dir / "inputs" / fix.units).write_bytes(b"changed")
    with pytest.raises(CheckFailedError, match="SHA-256"):
        season_calendar.load_rice_units(fix, grid)
