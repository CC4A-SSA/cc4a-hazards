import csv
import hashlib
import urllib.error
from pathlib import Path

import numpy as np
import pytest
import xarray as xr
import zarr
from pydantic import JsonValue

from cc4a_hazards import acquire, relief, tmax_offset
from cc4a_hazards.config import RunConfig, TmaxCorrection
from cc4a_hazards.errors import CheckFailedError, MissingInputError
from cc4a_hazards.tmax_offset import (
    CellValues,
    Coast,
    OffsetModel,
    decode,
    feature_matrix,
    relief_values,
    sea_mask,
)
from tests import synthetic
from tests.conftest import MakeRun


def test_cell_values_match_a_direct_calculation() -> None:
    rng = np.random.default_rng(4)
    days = np.arange("2020-01-01", "2021-12-31", dtype="datetime64[D]")
    months = days.astype("datetime64[M]").astype(int) % 12
    tmax = rng.normal(30, 3, (days.size, 5))
    tmin = tmax - rng.uniform(5, 15, tmax.shape)
    rain = np.where(rng.random(tmax.shape) < 0.3, rng.uniform(0, 30, tmax.shape), 0)
    for values in (tmax, tmin, rain):
        values[rng.random(values.shape) < 0.05] = np.nan
    sums = CellValues((5,))
    half = days.size // 2
    sums.add(tmax[:half], tmin[:half], rain[:half], months[:half])
    sums.add(tmax[half:], tmin[half:], rain[half:], months[half:])
    got = sums.values()
    clim = np.stack([np.nanmean(tmax[months == m], axis=0) for m in range(12)])
    np.testing.assert_allclose(got["tmax_mean"], np.nanmean(tmax, axis=0))
    np.testing.assert_allclose(got["tmax_range"], clim.max(axis=0) - clim.min(axis=0))
    np.testing.assert_allclose(got["tmax_sd"], np.nanstd(tmax - clim[months], axis=0), rtol=1e-6)
    np.testing.assert_allclose(got["tmin_mean"], np.nanmean(tmin, axis=0))
    np.testing.assert_allclose(got["dtr_mean"], np.nanmean(tmax - tmin, axis=0))
    np.testing.assert_allclose(got["rain_mm"], np.nanmean(rain, axis=0) * 365.25)
    ok = np.isfinite(rain)
    np.testing.assert_allclose(
        got["rain_days"], (ok & (np.nan_to_num(rain) >= 1)).sum(0) / ok.sum(0)
    )


def test_decode_marks_no_data() -> None:
    np.testing.assert_array_equal(
        decode(np.array([305, -32768], dtype=np.int16), -32768), [30.5, np.nan]
    )


def test_relief_values_average_the_cell_and_spread_around_it() -> None:
    heights, lats, lons = synthetic.relief(-1, 1, 35, 37)
    got = relief_values(heights, lats, lons, np.array([0.025]), np.array([36.025]), 0.05)
    inside = heights[(np.abs(lats - 0.025) < 0.025)][:, np.abs(lons - 36.025) < 0.025]
    near = heights[(np.abs(lats - 0.025) <= 0.25 + 1e-7)][:, np.abs(lons - 36.025) <= 0.25 + 1e-7]
    assert inside.size == 9
    assert got["cell_height_m"][0] == pytest.approx(inside.mean())
    assert got["roughness_m"][0] == pytest.approx(near.std())


def test_rounding_does_not_change_the_values_of_a_cell() -> None:
    heights, lats, lons = synthetic.relief(-1, 1, 35, 37)
    centre_lat, centre_lon = np.array([0.025, 0.075]), np.array([36.025, 36.475])
    exact = relief_values(heights, lats, lons, centre_lat, centre_lon, 0.05)
    for noise in (1e-12, -1e-12):
        nudged = relief_values(heights, lats, lons, centre_lat + noise, centre_lon - noise, 0.05)
        for name, values in exact.items():
            np.testing.assert_array_equal(nudged[name], values)
    coast = Coast(synthetic.relief)
    edge_lat = np.array([float(coast.lats[100] + coast.lats[101]) / 2])
    edge_lon = np.array([float(coast.lons[50] + coast.lons[51]) / 2])
    base = coast.distance_km(edge_lat, edge_lon)
    for noise in (1e-12, -1e-12):
        assert coast.distance_km(edge_lat + noise, edge_lon + noise) == pytest.approx(base)


def test_low_ground_inland_is_not_sea() -> None:
    heights = np.full((7, 7), 100.0)
    heights[:, -1] = -5.0
    heights[3, 2] = -150.0
    sea = sea_mask(heights)
    assert sea[:, -1].all()
    assert not sea[3, 2]


def test_coast_distance_grows_inland() -> None:
    coast = Coast(synthetic.relief)
    near, far = coast.distance_km(np.array([0.0, 0.0]), np.array([44.5, 40.0]))
    assert 30 < near < 80
    assert far == pytest.approx(5 * 111.2, rel=0.02)


def test_parse_ascii_reads_rows_and_ignores_the_coordinates() -> None:
    text = (
        "Dataset {\n} x;\n---------------------------------------------\n"
        "z.z[2][3]\n[0], 1.5, 2, 3\n[1], 4, 5, -6.25\n\nz.lat[2]\n0.1, 0.2\n"
    )
    np.testing.assert_array_equal(relief.parse_ascii(text, 2, 3), [[1.5, 2, 3], [4, 5, -6.25]])
    with pytest.raises(ValueError, match="held 1 of 3 rows"):
        relief.parse_ascii(text.replace("[1], 4, 5, -6.25", ""), 3, 3)


def test_relief_indices_follow_the_model_pixels() -> None:
    assert relief.row_of(-90) == 0
    assert relief.row_of(0.0) == 5400
    assert relief.col_of(20.01) == 12000
    assert relief.col_of(180) == relief.NCOLS - 1


def test_the_model_recovers_a_smooth_offset() -> None:
    rng = np.random.default_rng(5)
    n = 120
    lats, lons = rng.uniform(-10, 10, n), rng.uniform(30, 45, n)
    values = {name: rng.normal(0, 1, n) for name in tmax_offset.FEATURES if name != "log_coast_km"}
    values |= {"lat": lats, "lon": lons, "coast_km": rng.uniform(1, 800, n)}
    x = feature_matrix(values)
    truth = 1.0 + 0.8 * np.sin(lats / 4) + 0.5 * values["cell_height_m"]
    model = OffsetModel().fit(x, truth + rng.normal(0, 0.2, n))
    offset, se, se_station = model.predict(x)
    assert np.sqrt(np.mean((offset - truth) ** 2)) < 0.3
    assert (se <= se_station).all()
    summary = model.summary()
    assert summary["noise_sd_c"] == pytest.approx(0.2, abs=0.1)


def _station_table(cfg: RunConfig, path: Path, broken: str | None = None) -> str:
    """Write a station table made the way the station script makes it; return its SHA-256."""
    fix = cfg.tmax_correction
    assert fix is not None
    rng = np.random.default_rng(6)
    lats = synthetic.NORTH - synthetic.RES * rng.uniform(0.1, 11.9, 40)
    lons = synthetic.WEST + synthetic.RES * rng.uniform(0.1, 13.9, 40)
    rows = np.floor((synthetic.NORTH - lats) / synthetic.RES).astype(int)
    cols = np.floor((lons - synthetic.WEST) / synthetic.RES).astype(int)
    days = synthetic.days()
    pick = (days >= np.datetime64(f"{fix.first_year}-01-01")) & (
        days <= np.datetime64(f"{fix.last_year}-12-31")
    )
    months = days[pick].astype("datetime64[M]").astype(int) % 12
    sums = CellValues((lats.size,))
    sums.add(
        decode(synthetic.tmax_values()[pick][:, rows, cols], synthetic.TMAX_FILL),
        decode(synthetic.tmin_values()[pick][:, rows, cols], synthetic.TMAX_FILL),
        decode(synthetic.rainfall_values()[pick][:, rows, cols], synthetic.RAIN_FILL),
        months,
    )
    values = sums.values()
    centre_lat = synthetic.NORTH - (rows + 0.5) * synthetic.RES
    centre_lon = synthetic.WEST + (cols + 0.5) * synthetic.RES
    heights, zlats, zlons = synthetic.relief(-6, 6, 29, 41)
    values |= relief_values(heights, zlats, zlons, centre_lat, centre_lon, synthetic.RES)
    values["coast_km"] = Coast(synthetic.relief).distance_km(centre_lat, centre_lon)
    values["height_diff_m"] = rng.normal(0, 30, lats.size)
    values["bias"] = 1.0 + 0.3 * lats + rng.normal(0, 0.3, lats.size)
    # The first station inside the run's box (source rows 6 to 15, columns 6 to 17).
    inside = int(np.flatnonzero((rows >= 6) & (rows < 16) & (cols >= 6) & (cols < 18))[0])
    columns = [n for n in tmax_offset.FEATURES if n not in ("lat", "lon", "log_coast_km")]
    columns += ["coast_km", "bias"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["station", "lat", "lon", *columns])
        for i in range(lats.size):
            if not np.isfinite(values["tmax_mean"][i]):
                continue
            row = [round(float(values[c][i]), 6) for c in columns]
            if broken and i == inside:
                row[columns.index(broken)] += 1.0
            writer.writerow([f"S{i:02d}", lats[i], lons[i], *row])
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _correction(make_run: MakeRun, data_dir: Path, broken: str | None = None) -> RunConfig:
    plain = make_run(
        tmax_correction={
            "stations": "s.csv",
            "sha256": "0" * 64,
            "first_year": 2020,
            "last_year": 2021,
        }
    )
    (data_dir / "inputs").mkdir(exist_ok=True)
    digest = _station_table(plain, data_dir / "inputs" / "s.csv", broken)
    return make_run(
        tmax_correction={
            "stations": "s.csv",
            "sha256": digest,
            "first_year": 2020,
            "last_year": 2021,
        }
    )


def _build(cfg: RunConfig, tmp_path: Path) -> tuple[dict[str, JsonValue], Path]:
    daily, out = tmp_path / "daily", tmp_path / "offset"
    daily.mkdir()
    out.mkdir()
    acquire.build(cfg, {}, daily)
    details = tmax_offset.build(cfg, {"acquire": daily}, out, fetch=synthetic.relief)
    return details, out


def test_the_stage_estimates_every_land_cell(
    make_run: MakeRun, data_dir: Path, tmp_path: Path
) -> None:
    cfg = _correction(make_run, data_dir)
    details, out = _build(cfg, tmp_path)
    assert details["corrected"] is True
    with (data_dir / "inputs" / "s.csv").open(encoding="utf-8") as handle:
        assert details["stations"] == len(list(csv.DictReader(handle)))
    gaps = details["largest_gap_from_station_table"]
    assert isinstance(gaps, dict)
    assert gaps
    assert max(float(str(gap)) for gap in gaps.values()) < 1e-3
    layer = xr.open_zarr(out / tmax_offset.STORE)
    land = ~synthetic.ocean()[6:16, 6:18]
    assert np.isfinite(layer.offset.values[land]).all()
    assert np.isnan(layer.offset.values[~land]).all()
    assert (layer.se.values[land] <= layer.se_station.values[land]).all()
    assert layer.offset.attrs["units"] == "degC"


def test_a_cell_without_rainfall_gets_no_estimate(
    make_run: MakeRun, data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _correction(make_run, data_dir)
    original = tmax_offset._cell_values

    def without_rain(
        cfg: RunConfig,
        fix: TmaxCorrection,
        daily: zarr.Group,
        land: np.ndarray,
        nights: zarr.Group | None = None,
    ) -> dict[str, np.ndarray]:
        values = original(cfg, fix, daily, land, nights)
        values["rain_mm"][0, 0] = np.nan
        return values

    monkeypatch.setattr(tmax_offset, "_cell_values", without_rain)
    details, out = _build(cfg, tmp_path)
    assert details["cells_without_all_values"] == 1
    layer = xr.open_zarr(out / tmax_offset.STORE)
    land = ~synthetic.ocean()[6:16, 6:18]
    assert land[0, 0]
    assert np.isnan(layer.offset.values[0, 0])
    others = land.copy()
    others[0, 0] = False
    assert np.isfinite(layer.offset.values[others]).all()


def test_a_table_made_differently_is_refused(
    make_run: MakeRun, data_dir: Path, tmp_path: Path
) -> None:
    cfg = _correction(make_run, data_dir, broken="tmax_mean")
    with pytest.raises(CheckFailedError, match="remake it"):
        _build(cfg, tmp_path)


def test_a_changed_or_missing_table_is_refused(
    make_run: MakeRun, data_dir: Path, tmp_path: Path
) -> None:
    cfg = _correction(make_run, data_dir)
    table = data_dir / "inputs" / "s.csv"
    table.write_text(table.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(CheckFailedError, match="SHA-256"):
        _build(cfg, tmp_path)
    table.unlink()
    assert cfg.tmax_correction is not None
    with pytest.raises(MissingInputError, match="is missing"):
        tmax_offset.read_stations(cfg.tmax_correction)


def test_without_a_correction_the_offset_is_zero(make_run: MakeRun, tmp_path: Path) -> None:
    details, out = _build(make_run(), tmp_path)
    assert details == {"corrected": False}
    layer = xr.open_zarr(out / tmax_offset.STORE)
    land = ~synthetic.ocean()[6:16, 6:18]
    assert (layer.offset.values[land] == 0).all()
    assert "No correction" in layer.offset.attrs["comment"]


def test_the_minimum_stage_reads_its_own_table_and_the_local_copy(
    make_run: MakeRun, data_dir: Path, tmp_path: Path
) -> None:
    cfg = _correction(make_run, data_dir)
    fix = cfg.tmax_correction
    assert fix is not None
    both = make_run(tmax_correction=fix.model_dump(), tmin_correction=fix.model_dump())
    _, out = _build(both, tmp_path)
    nights, low = tmp_path / "nights", tmp_path / "low"
    nights.mkdir()
    low.mkdir()
    acquire.build_tmin(both, {"acquire": tmp_path / "daily"}, nights)
    details = tmax_offset.build_tmin(
        both, {"acquire": tmp_path / "daily", "acquire-tmin": nights}, low, synthetic.relief
    )
    assert details["corrected"] is True
    # Fitted on the same table, from the local copy of the minimum rather than the
    # source, the minimum's stage gives the same offsets as the maximum's.
    high = xr.open_zarr(out / tmax_offset.STORE)
    night = xr.open_zarr(low / tmax_offset.TMIN_STORE)
    np.testing.assert_allclose(night.offset.values, high.offset.values, atol=1e-5)
    assert "minimum" in night.offset.attrs["long_name"]
    assert night.attrs["corrected"] == 1


def test_relief_tiles_are_kept_and_read_again(
    monkeypatch: pytest.MonkeyPatch, data_dir: Path
) -> None:
    calls = {"n": 0}

    def counted(url: str) -> str:
        calls["n"] += 1
        return _fake_server(url)

    monkeypatch.setattr(relief, "_get", counted)
    first = relief.fetch(-0.2, 0.1, 36.0, 36.3)
    assert calls["n"] == 1
    assert len(list((data_dir / relief.CACHE).glob("*.npy"))) == 1
    again = relief.fetch(-0.2, 0.1, 36.0, 36.3)
    assert calls["n"] == 1
    np.testing.assert_array_equal(first[0], again[0])


def test_correction_years_must_lie_in_the_run(make_run: MakeRun) -> None:
    with pytest.raises(ValueError, match="must lie within the run"):
        make_run(tmax_correction={"stations": "s.csv", "sha256": "0" * 64})


def _fake_server(url: str) -> str:
    """Answer a relief request the way the OPeNDAP server does, with height = row + col / 1e5."""
    query = url.split("z.z", 1)[1]
    (r0, rs, r1), (c0, cs, c1) = (
        tuple(int(v) for v in part.split(":")) for part in query.strip("[]").split("][")
    )
    rows, cols = range(r0, r1 + 1, rs), range(c0, c1 + 1, cs)
    lines = [f"[{i}], " + ", ".join(f"{r + c / 1e5}" for c in cols) for i, r in enumerate(rows)]
    return "Dataset {\n} x;\n---------------------------------------------\nz.z\n" + "\n".join(
        lines
    )


def test_fetch_reads_a_box_in_tiles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(relief, "_get", _fake_server)
    monkeypatch.setattr(relief, "TILE", 7)
    heights, lats, lons = relief.fetch(-0.2, 0.1, 36.0, 36.3, stride=2)
    rows = np.arange(relief.row_of(-0.2), relief.row_of(0.1) + 1, 2)
    cols = np.arange(relief.col_of(36.0), relief.col_of(36.3) + 1, 2)
    np.testing.assert_allclose(heights, rows[:, None] + cols[None, :] / 1e5)
    np.testing.assert_allclose(lats, -90 + (rows + 0.5) / 60)
    np.testing.assert_allclose(lons, -180 + (cols + 0.5) / 60)


def test_fetch_refuses_an_empty_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    zeros = "Dataset {\n} x;\n---------------------------------------------\n"

    def empty(url: str) -> str:
        text = _fake_server(url).split("\n", 4)[4]
        return zeros + "\n".join(
            line.split(",")[0] + ", " + ", ".join("0" for _ in line.split(",")[1:])
            for line in text.splitlines()
        )

    monkeypatch.setattr(relief, "_get", empty)
    with pytest.raises(ValueError, match="came back empty"):
        relief.fetch(0, 0.1, 36, 36.1)


def test_a_failed_transfer_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cc4a_hazards.relief.time.sleep", lambda _: None)
    calls = {"n": 0}

    class Reply:
        def __enter__(self) -> "Reply":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"ok"

    def flaky(request: object, timeout: float) -> Reply:
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.URLError("busy")
        return Reply()

    monkeypatch.setattr("cc4a_hazards.relief.urllib.request.urlopen", flaky)
    assert relief._get("https://example.invalid") == "ok"
    assert calls["n"] == 3

    def down(request: object, timeout: float) -> Reply:
        raise urllib.error.URLError("down")

    monkeypatch.setattr("cc4a_hazards.relief.urllib.request.urlopen", down)
    with pytest.raises(urllib.error.URLError):
        relief._get("https://example.invalid")
