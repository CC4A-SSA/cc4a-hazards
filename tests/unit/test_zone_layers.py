import hashlib
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from cc4a_hazards import acquire, dekad_cube, onset, tmax_offset, zone_layers
from cc4a_hazards.config import ZoneCountries
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.grid import Grid
from cc4a_hazards.zones import YEAR_DAYS, dekad_mean_lengths, warmth_band
from tests import synthetic
from tests.conftest import MakeRun
from tests.unit.test_season_calendar import _seasonal_run


def test_a_class_includes_its_upper_limit() -> None:
    values = np.array([0.2, 0.2001, 0.65, 0.66, 5.0])
    assert zone_layers.classify(values, zone_layers.UNEP_AI).tolist() == [1, 2, 3, 4, 4]


def test_hargreaves_gives_the_hand_worked_value() -> None:
    # 0.0023 x 15 x (25 + 17.8) x sqrt(10) = 4.669 mm a day
    out = zone_layers.hargreaves_mm(np.array([30.0]), np.array([20.0]), np.array([15.0]))
    assert out[0] == pytest.approx(4.669, abs=1e-3)


def test_radiation_at_the_equator_in_march_is_about_fifteen_mm() -> None:
    # FAO-56 Annex 2: about 37.9 MJ per square metre a day, 15.5 mm, in mid-March at 0 degrees.
    ra = zone_layers.extraterrestrial_mm(np.array([0.0]), np.array([75.0]))
    assert 15.0 < ra[0, 0] < 16.0


def test_the_worked_example_gets_its_three_codes() -> None:
    # The cell near Nakuru quoted in decision 0029 and the Hub record.
    one = {
        "gdd0": 6660.115, "aridity": 0.731, "tseason_c": 0.584, "lgp_days": 239.678,
        "lgp_tmean_c": 18.083, "tmean_c": 18.234, "tmin_month_sl_c": 27.745, "regime": 2.0,
    }  # fmt: skip
    codes = zone_layers.zone_codes({k: np.array([v]) for k, v in one.items()})
    assert codes["cc4a32"][0] == 242
    assert codes["gyga"][0] == 6501
    assert codes["aez_fao"][0] == 7  # cool sub-humid


def test_a_missing_value_gives_no_zone() -> None:
    one = {
        "gdd0": np.nan, "aridity": 0.5, "tseason_c": 1.0, "lgp_days": 100.0,
        "lgp_tmean_c": 25.0, "tmean_c": 25.0, "tmin_month_sl_c": 25.0, "regime": 1.0,
    }  # fmt: skip
    codes = zone_layers.zone_codes({k: np.array([v]) for k, v in one.items()})
    assert all(c[0] == 0 for c in codes.values())


def test_the_growing_period_needs_water_and_warmth() -> None:
    days = np.tile(dekad_mean_lengths(2001, 2002), 2)
    wet = np.full((days.size, 3), 50.0)
    demand = np.full((days.size, 3), 40.0)
    tmean = np.full((days.size, 3), 25.0)
    wet[:, 1] = 0.0  # never rains
    tmean[:, 2] = 4.0  # too cold
    grow, warmth = zone_layers.growing_period(wet, demand, tmean, days)
    assert grow[0] == pytest.approx(days[:36].sum())
    assert grow[1] == 0
    assert grow[2] == 0
    assert warmth[0] == pytest.approx(25.0)
    assert np.isnan(warmth[1])


def _zones(make_run: MakeRun, root: Path, monkeypatch: pytest.MonkeyPatch) -> xr.Dataset:
    monkeypatch.setattr(zone_layers, "YEARS", (2016, 2020))
    cfg = _seasonal_run(make_run, degree_day_bases_c=[0, 10, 30])
    names = ("daily", "tmin", "offset", "dekads", "onset", "zones")
    daily, nights, offset, dekads, seasons, out = (root / name for name in names)
    for directory in (daily, nights, offset, dekads, seasons, out):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    acquire.build_tmin(cfg, {"acquire": daily}, nights)
    tmax_offset.build(cfg, {"acquire": daily}, offset)
    dekad_cube.build(cfg, {"acquire": daily, "acquire-tmin": nights, "tmax-offset": offset}, dekads)
    onset.build(cfg, {"acquire": daily}, seasons)
    details = zone_layers.build(cfg, {"dekads": dekads, "onset": seasons}, out, synthetic.relief)
    assert details["climate_years"] == [2016, 2020]
    opened: xr.Dataset = xr.open_zarr(out / zone_layers.STORE, mask_and_scale=True)
    return opened


def test_the_stage_writes_values_and_zones(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    z = _zones(make_run, tmp_path, monkeypatch)
    assert z.sizes == {"lat": 10, "lon": 12}
    land = np.isfinite(z.rain_mm.values)
    assert land.any()
    assert not land.all()  # the synthetic ocean
    # 20 to 30 degC every day: 25 degree days a day above 0 degC.
    gdd = 25 * dekad_mean_lengths(2016, 2020).sum()
    assert np.allclose(z.gdd0.values[land], gdd, atol=0.01)
    assert (z.thermal4.values[land] == warmth_band(np.array([gdd / YEAR_DAYS]))[0]).all()
    assert np.allclose(z.tseason_c.values[land], 0, atol=1e-6)
    assert (z.gyga.values[land] % 10 == 1).all()  # lowest seasonality class
    # One rainy season in the west, two in the middle, dry in the east.
    assert (z.modality.values[:, 0] == 1).all()
    assert (z.modality.values[:, 1:6] == 2).all()
    east = land & (np.arange(12) >= 7)[None, :]
    assert (z.moisture4.values[east] == 1).all()
    assert (z.lgp_days.values[east] == 0).all()
    assert (z.lgp_days.values[:, 0] > 60).all()
    cc = z.thermal4.values * 100 + z.moisture4.values * 10 + z.modality.values
    assert (z.cc4a32.values[land] == cc[land]).all()
    assert np.isnan(z.cc4a32.values[~land]).all()  # stored 0, the no-zone value, read as no data
    assert np.isfinite(z.height_m.values[land]).all()


def test_the_stage_refuses_a_cube_without_base_zero(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(zone_layers, "YEARS", (2016, 2020))
    cfg = _seasonal_run(make_run, degree_day_bases_c=[10, 30])
    names = ("daily", "tmin", "offset", "dekads", "onset", "zones")
    daily, nights, offset, dekads, seasons, out = (tmp_path / name for name in names)
    for directory in (daily, nights, offset, dekads, seasons, out):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    acquire.build_tmin(cfg, {"acquire": daily}, nights)
    tmax_offset.build(cfg, {"acquire": daily}, offset)
    dekad_cube.build(cfg, {"acquire": daily, "acquire-tmin": nights, "tmax-offset": offset}, dekads)
    onset.build(cfg, {"acquire": daily}, seasons)
    with pytest.raises(CheckFailedError, match="no degree days above 0"):
        zone_layers.build(cfg, {"dekads": dekads, "onset": seasons}, out, synthetic.relief)


def _countries(data_dir: Path) -> dict[str, str]:
    """A country grid for the seasonal run's box (10 by 12 cells): country 1 in the west."""
    codes = np.zeros((10, 12), dtype=np.int16)
    codes[:, :4] = 1
    inputs = data_dir / "inputs"
    inputs.mkdir(exist_ok=True)
    path = inputs / "countries.npz"
    np.savez(path, codes=codes, iso3=np.array(["AAA"]), west=33.0, north=2.0, res=0.5)
    return {"grid": "countries.npz", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def test_cells_outside_the_countries_get_no_zone(
    make_run: MakeRun, tmp_path: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(zone_layers, "YEARS", (2016, 2020))
    cfg = _seasonal_run(make_run, degree_day_bases_c=[0, 10], zone_countries=_countries(data_dir))
    names = ("daily", "tmin", "offset", "dekads", "onset", "zones")
    daily, nights, offset, dekads, seasons, out = (tmp_path / name for name in names)
    for directory in (daily, nights, offset, dekads, seasons, out):
        directory.mkdir()
    acquire.build(cfg, {}, daily)
    acquire.build_tmin(cfg, {"acquire": daily}, nights)
    tmax_offset.build(cfg, {"acquire": daily}, offset)
    dekad_cube.build(cfg, {"acquire": daily, "acquire-tmin": nights, "tmax-offset": offset}, dekads)
    onset.build(cfg, {"acquire": daily}, seasons)
    details = zone_layers.build(cfg, {"dekads": dekads, "onset": seasons}, out, synthetic.relief)
    assert details["countries"] == 1
    z = xr.open_zarr(out / zone_layers.STORE, mask_and_scale=False)
    assert (z.cc4a32.values[:, 4:] == 0).all()
    assert np.isnan(z.gdd0.values[:, 4:]).all()
    assert (z.cc4a32.values[:, :4] > 0).all()
    assert (z.country.values[:, :4] == 1).all()
    assert z.country.attrs["iso3"] == "AAA"


def test_a_country_grid_with_another_checksum_is_refused(data_dir: Path) -> None:
    fix = ZoneCountries.model_validate(_countries(data_dir) | {"sha256": "0" * 64})
    grid = Grid.from_bbox(33.0, -3.0, 39.0, 2.0, 0.5)
    with pytest.raises(CheckFailedError, match="SHA-256"):
        zone_layers.load_countries(fix, grid)


def test_a_country_grid_off_the_run_grid_lines_is_refused(data_dir: Path) -> None:
    fix = ZoneCountries.model_validate(_countries(data_dir))
    grid = Grid.from_bbox(33.25, -3.0, 39.25, 2.0, 0.5)
    with pytest.raises(CheckFailedError, match="grid lines"):
        zone_layers.load_countries(fix, grid)
