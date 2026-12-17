r"""Compare calendar planting dates with the rainfall onset of the ``onset`` stage.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with rasterio --with matplotlib --with xarray \\
        --with netcdf4 python scripts/compare_planting_with_onset.py \\
        RUN_FILE GGCMI_DIR ASAP_DIR SPAM_RAINFED.csv OUT.txt

How far does each calendar's planting date sit from the year-by-year rainfall onset
(decision 0011)? Research note ``docs/research/sowing-and-cycle-length.md``.

- **Onset** (stage ``onset``): the median over the years of each season's onset.
- **GGCMI phase 3** (Jagermeyr et al. 2021): ``planting_day`` of the rain-fed calendar,
  ``{crop}_rf_ggcmi_crop_calendar_phase3_v1.01.nc4`` in ``GGCMI_DIR``, 0.5 degree,
  sampled at each cell's centre. One season per crop.
- **ASAP** (JRC, version 5): start of each greenness season, as in
  ``compare_season_starts.py``. Not crop-specific.

Each cell is weighted by the crop's rain-fed physical area in MapSPAM 2020
(``spam2020V1r2_SSA_A_TR.csv``). A calendar date is compared with the nearer of the
cell's onsets when the rainfall has two seasons. Gaps are calendar less onset, in days:
positive means the calendar plants after the rains begin.
"""

from __future__ import annotations

import csv
import importlib
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import xarray as xr
import zarr
from numpy.typing import NDArray

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import BIANNUAL, NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage

Array = NDArray[np.float64]
CROPS = {
    "maize": ("mai", "maiz"),
    "sorghum": ("sor", "sorg"),
    "millet": ("mil", "pmil"),
    "bean": ("bea", "bean"),
    "groundnut": ("nut", "grou"),
}
MIN_HA = 1.0


def spam_area(path: Path, column: str, cell_lats: Array, cell_lons: Array) -> Array:
    """Return MapSPAM 2020 physical area of one crop (column prefix), hectares, per cell."""
    step = 1 / 12
    lat_grid, lon_grid = np.meshgrid(cell_lats, cell_lons, indexing="ij")
    key = np.floor((90 - lat_grid) / step).astype(np.int64) * 10**6 + np.floor(
        (lon_grid + 180) / step
    ).astype(np.int64)
    keys, count = np.unique(key, return_counts=True)
    wanted = dict(zip(keys.tolist(), count.tolist(), strict=True))
    area: dict[int, float] = {}
    with path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        name = next(c for c in reader.fieldnames or [] if c.startswith(f"{column}_"))
        for row in reader:
            k = int(np.floor((90 - float(row["y"])) / step)) * 10**6 + int(
                np.floor((float(row["x"]) + 180) / step)
            )
            if k in wanted:
                area[k] = float(row[name])
    shares = np.vectorize(lambda k: area.get(int(k), 0.0) / wanted[int(k)])(key)
    return np.asarray(shares, dtype=np.float64)


def ggcmi_planting(path: Path, cell_lats: Array, cell_lons: Array) -> Array:
    """Return GGCMI planting day (0 = 1 January) at each cell centre."""
    with xr.open_dataset(path, decode_times=False) as ds:
        day = ds["planting_day"].sel(
            lat=xr.DataArray(cell_lats, dims="y"),
            lon=xr.DataArray(cell_lons, dims="x"),
            method="nearest",
        )
        return np.asarray(day.values, dtype=np.float64) - 1


def nearest_gap(
    date: Array, onsets: Array, two: NDArray[np.bool_], gap_fn: Callable[[Array, Array], Array]
) -> Array:
    """Return date less the nearer onset (the first onset where the cell has one season)."""
    g1 = gap_fn(date, onsets[0])
    g2 = gap_fn(date, onsets[1])
    near = np.where(two & (np.abs(g2) < np.abs(g1)), g2, g1)
    return np.asarray(near, dtype=np.float64)


def summary(label: str, gap: Array, w: Array) -> str:
    """Return one line: weighted median and quartiles of the gap, share within 30 days."""
    ok = np.isfinite(gap) & (w > 0)
    if not ok.any():
        return f"   {label:<34} no cells"
    g, ww = gap[ok], w[ok]
    order = np.argsort(g)
    cum = np.cumsum(ww[order]) / ww.sum()
    q = [float(g[order][min(int(np.searchsorted(cum, p)), g.size - 1)]) for p in (0.5, 0.25, 0.75)]
    close = 100 * ww[np.abs(g) <= 30].sum() / ww.sum()
    return (
        f"   {label:<34} {ww.sum() / 1000:>9.0f} {q[0]:>+7.0f} {q[1]:>+6.0f} {q[2]:>+6.0f}"
        f" {close:>9.0f}%"
    )


def main(argv: list[str]) -> int:
    """Compare and report."""
    if len(argv) != 6:
        print(__doc__, file=sys.stderr)
        return 2
    cfg = load_run(Path(argv[1]))
    ggcmi_dir, asap_dir, spam, out = Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5])
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        print(f"run 'cc4a-hazards onset {argv[1]}' first", file=sys.stderr)
        return 3
    sys.path.insert(0, str(Path(__file__).parent))
    seasons = importlib.import_module("compare_season_starts")

    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    cell_lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    cell_lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    regime = np.asarray(store.array_of(group, "regime")[:])
    onset = np.asarray(store.array_of(group, "onset")[:], dtype=np.float64)
    onset[onset == NO_DATE] = np.nan
    a_start = np.nanmedian(onset, axis=0) % 365  # (season, lat, lon)
    two = regime == BIANNUAL

    res = cfg.resolution_deg
    bounds = (
        cell_lons[0] - res / 2,
        cell_lats[-1] - res / 2,
        cell_lons[-1] + res / 2,
        cell_lats[0] + res / 2,
    )
    crop, lats, lons = seasons.read_asap(asap_dir / "asap_mask_crop_v04.tif", bounds)
    crop = np.where(np.isfinite(crop), crop, 0.0)
    crop = crop / 200 if np.nanmax(crop) > 100 else crop / 100
    nseas, _, _ = seasons.read_asap(asap_dir / "phenonseasons_v05.tif", bounds)
    s1, _, _ = seasons.read_asap(asap_dir / "phenos1_v05.tif", bounds)
    s2, _, _ = seasons.read_asap(asap_dir / "phenos2_v05.tif", bounds)

    def gather(values: Array) -> Array:
        return np.asarray(
            seasons.to_cells(values, crop, lats, lons, cell_lats, cell_lons, res, "circular")
        )

    b1 = gather(seasons.dekad_day(s1))
    b2 = gather(np.where(nseas == 2, seasons.dekad_day(s2), np.nan))
    gap = seasons.circular_gap

    lines = [
        f"Run {cfg.name}: calendar planting less rainfall onset (median over years), days.",
        "Weight: MapSPAM 2020 rain-fed physical area of the crop. Positive = after onset.",
        "",
        f"   {'calendar, crop':<34} {'kha':>9} {'median':>7} {'25%':>6} {'75%':>6}"
        f" {'|gap|<=30':>10}",
    ]
    for name, (code, column) in CROPS.items():
        w = spam_area(spam, column, cell_lats, cell_lons)
        w = np.where((w >= MIN_HA / 100) & (regime > 0), w, 0.0)
        path = ggcmi_dir / f"{code}_rf_ggcmi_crop_calendar_phase3_v1.01.nc4"
        g = nearest_gap(ggcmi_planting(path, cell_lats, cell_lons), a_start, two, gap)
        lines.append(summary(f"GGCMI3 {name}", g, w))
        b_near = np.where(
            np.isfinite(b2) & (np.abs(gap(b2, a_start[0])) < np.abs(gap(b1, a_start[0]))), b2, b1
        )
        asap_gap = nearest_gap(b_near, a_start, two, gap)
        lines.append(summary(f"ASAP greenness start, {name} area", asap_gap, w))
    text = "\n".join(lines)
    out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
