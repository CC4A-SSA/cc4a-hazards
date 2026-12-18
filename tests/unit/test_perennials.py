import hashlib
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards import perennials, validity
from cc4a_hazards.config import CaneIrrigation
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.grid import Grid
from cc4a_hazards.perennials import (
    NO_VALUE,
    RULE_LARGER,
    RULE_LONGEST,
    RULE_ONE_SEASON,
    RULE_ZONE,
    arabica_main,
    percentile_tiers,
    warm_again,
)
from cc4a_hazards.season_calendar import CycleMethod
from cc4a_hazards.seasons import MIDPOINTS
from tests.conftest import MakeRun
from tests.unit.test_season_calendar import METHODS, _build, _seasonal_run


def _months(dry: list[int], wet_after: dict[int, float]) -> np.ndarray:
    """Twelve monthly totals: 10 mm in dry months, 120 elsewhere, set totals after onsets."""
    values = np.full(12, 120.0)
    values[dry] = 10.0
    for month, total in wet_after.items():
        values[[month, (month + 1) % 12, (month + 2) % 12]] = total / 3
    return values


def test_arabica_takes_the_season_after_the_longest_dry_spell_unless_rains_are_larger() -> None:
    longest = _months([0, 1, 5, 6, 7, 8], {2: 300, 9: 300})  # Jan-Feb dry, Jun-Sep dry
    larger = _months([0, 1, 5, 6, 7, 8], {2: 450, 9: 300})
    one = _months([5, 6, 7, 8], {9: 300})
    zoned = longest.copy()
    monthly = np.stack([longest, larger, one, zoned], axis=1)
    onset = np.array([[2, 2, 9, 2], [9, 9, 9, 9]])
    has = np.array([[True, True, False, True], [True, True, True, True]])
    lats = np.array([10.0, 10.0, 10.0, -3.3])  # the last cell is in northern Tanzania
    lons = np.array([20.0, 20.0, 20.0, 37.0])
    main, both, rule = arabica_main(monthly, onset, has, lats, lons)
    assert main.tolist() == [1, 0, 1, 1]
    assert rule.tolist() == [RULE_LONGEST, RULE_LARGER, RULE_ONE_SEASON, RULE_ZONE]
    assert both.tolist() == [False, True, False, False]


def test_the_zone_table_sets_central_kenya_and_a_fallback_day() -> None:
    monthly = _months([5, 6, 7, 8], {2: 300, 9: 300})[:, None]  # the rule says S2
    main, both, rule = arabica_main(
        monthly,
        np.array([[2], [9]]),
        np.ones((2, 1), dtype=bool),
        np.array([-0.42]),
        np.array([36.95]),
    )
    assert (main.tolist(), both.tolist(), rule.tolist()) == ([0], [True], [RULE_ZONE])
    day = perennials.zone_fallback_day(np.array([-3.3, 0.0]), np.array([37.35, 37.0]))
    assert day[0] == 298
    assert np.isnan(day[1])


def test_both_flowerings_count_in_the_uganda_zones() -> None:
    monthly = _months([0, 1, 5, 6, 7, 8], {2: 300, 9: 300})[:, None]
    _, both, _ = arabica_main(
        monthly,
        np.array([[2], [9]]),
        np.ones((2, 1), dtype=bool),
        np.array([1.2]),
        np.array([34.3]),
    )
    assert both.tolist() == [True]


def test_tiers_mark_the_rare_years_of_each_cell() -> None:
    values = np.tile(np.arange(1.0, 51.0)[:, None], (1, 2))
    values[:, 1] = np.nan
    tiers = percentile_tiers(values)
    assert (tiers[:, 1] == NO_VALUE).all()
    # 50 years: the 10th, 5th and 2nd percentiles fall at 5.9, 3.45 and 1.98.
    assert tiers[:7, 0].tolist() == [3, 2, 2, 1, 1, 0, 0]


def test_tea_starts_when_it_is_warm_again() -> None:
    tmean = np.full((36, 2), 20.0)
    tmean[15:24, 0] = 12.0  # cool from the 16th to the 24th dekad
    start = warm_again(tmean)
    assert start[0] == pytest.approx(MIDPOINTS[24] - 5)
    assert np.isnan(start[1])


def test_the_stage_writes_windows_tiers_and_flags_per_harvest(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cc4a_hazards import season_calendar

    methods: tuple[CycleMethod, ...] = METHODS
    monkeypatch.setattr(season_calendar, "load_methods", lambda: methods)
    cfg = _seasonal_run(make_run)
    _build(cfg, tmp_path)
    out = tmp_path / "perennials"
    out.mkdir()
    details = perennials.build(
        cfg,
        {
            "calendar": tmp_path / "calendar",
            "onset": tmp_path / "onset",
            "dekads": tmp_path / "dekads",
        },
        out,
    )
    ds = xr.open_zarr(out / perennials.STORE, mask_and_scale=False)
    crops = ds.crop.attrs["flag_meanings"].split()
    assert crops == list(perennials.CROPS)
    cal = xr.open_zarr(tmp_path / "calendar" / season_calendar.STORE, mask_and_scale=False)
    seasons = cal.seasons.values
    robusta, cocoa = crops.index("robusta"), crops.index("cocoa")
    tier = ds.drought_tier.values
    # Robusta's second harvest only where the cell has two seasons.
    second = tier[robusta, 1]
    assert (second[:, seasons == 2] != NO_VALUE).any()
    assert (second[:, seasons == 1] == NO_VALUE).all()
    # Cocoa's damage flag is its extreme tier; the lagged slot is empty.
    damage = ds.perennial_damage.values[cocoa, 0]
    held = tier[cocoa, 0] != NO_VALUE
    assert held.any()
    assert ((damage == 1) == (tier[cocoa, 0] == 3))[held].all()
    assert (ds.tier_lagged.values[cocoa, 0][held] == 0).all()
    assert "not estimated" in ds.drought_tier.attrs["comment"]
    cane = ds.crop_year_degree_days.values
    assert (cane[cane != perennials.INT_FILL] >= 0).all()
    # Cane crop-years are judged against the heat function's range (decision 0022).
    beyond = ds.cane_heat_beyond_valid_range.values
    valid = ds.cane_heat_beyond_valid_range.attrs
    assert (valid["valid_commodity"], valid["valid_hazard"]) == ("sugarcane", "heat")
    top = float(valid["valid_metric_max"])
    held = cane != perennials.INT_FILL
    assert (beyond[~held] == validity.NO_SEASON).all()
    assert ((beyond == validity.ABOVE) == (cane > top * 100))[held].all()
    assert set(np.unique(beyond[held])) <= {validity.WITHIN, validity.ABOVE}
    counts = details["cane_heat_beyond_valid_range"]
    assert isinstance(counts, dict)
    assert counts["crop_years_judged"] == int(held.sum())
    assert counts["valid_metric_max"] == top
    assert details["evidence_snapshot_sha256"] == validity.snapshot_source()["snapshot_sha256"]
    assert str(details["irrigated_share"]).startswith("not applied")


def test_cane_crop_years_above_the_valid_range_are_flagged() -> None:
    valid = validity.range_for(validity.load_table(), "sugarcane", "heat")
    assert valid is not None
    assert valid.high is not None
    heat = np.array([[0.0, valid.high, valid.high + 1.0, np.nan]])
    flags = validity.flag(heat, np.isfinite(heat), valid)
    assert flags.tolist() == [
        [validity.WITHIN, validity.WITHIN, validity.ABOVE, validity.NO_SEASON]
    ]


def _share_file(root: Path) -> str:
    """A 3 x 4 MapSPAM-like share grid of 1 degree cells from 30 E, 2 N."""
    share = np.array(
        [[0.0, 0.5, 0.9, np.nan], [1.0, 0.2, np.nan, 0.8], [0.1, 0.1, 0.1, 0.1]],
        dtype=np.float32,
    )
    (root / "inputs").mkdir(parents=True, exist_ok=True)
    path = root / "inputs" / "share.npz"
    np.savez(path, share=share, total_ha=np.ones_like(share), west=30.0, north=2.0, step=1.0)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_cane_share_is_read_at_cell_centres(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CC4A_HAZARDS_DATA", str(tmp_path))
    fix = CaneIrrigation(share="share.npz", share_sha256=_share_file(tmp_path))
    grid = Grid(res=0.5, west=29.5, north=2.5, ncols=4, nrows=4)
    out = perennials.load_cane_share(fix, grid)
    # Rows of the run grid: 2.25 (outside), 1.75, 1.25 (share row 0), 0.75 (share row 1).
    assert np.isnan(out[0]).all()
    assert np.isnan(out[1:, 0]).all()  # 29.75 E is west of the share grid
    assert out[1, 1:].tolist() == [0.0, 0.0, 0.5]
    assert out[3, 1:].tolist() == pytest.approx([1.0, 1.0, 0.2])
    bad = CaneIrrigation(share="share.npz", share_sha256="0" * 64)
    with pytest.raises(CheckFailedError, match="SHA-256"):
        perennials.load_cane_share(bad, grid)


def test_irrigated_cane_gets_no_drought_window(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cc4a_hazards import season_calendar

    methods: tuple[CycleMethod, ...] = METHODS
    monkeypatch.setattr(season_calendar, "load_methods", lambda: methods)
    cfg = _seasonal_run(make_run)
    _build(cfg, tmp_path)
    grid = cfg.grid()
    share = np.zeros(grid.shape)
    share[:, :3] = 0.9  # three western columns irrigated; the cells east of them not
    monkeypatch.setattr(perennials, "load_cane_share", lambda fix, g: share)
    cfg = cfg.model_copy(
        update={"cane_irrigation": CaneIrrigation(share="s.npz", share_sha256="0" * 64)}
    )
    out = tmp_path / "perennials"
    out.mkdir()
    details = perennials.build(
        cfg,
        {k: tmp_path / k for k in ("calendar", "onset", "dekads")},
        out,
    )
    ds = xr.open_zarr(out / perennials.STORE, mask_and_scale=False)
    cane = list(perennials.CROPS).index("sugarcane")
    rain = ds.drought_rain.values[cane, 0]
    assert (rain[:, :, :3] == perennials.INT_FILL).all()
    assert (rain[:, :, 3:6] != perennials.INT_FILL).any()
    assert (ds.cane_irrigated_share.values[:, 0] == 90).all()
    assert (ds.crop_year_degree_days.values[:, :, 0] != perennials.INT_FILL).any()
    assert isinstance(details["irrigated_share"], dict)
