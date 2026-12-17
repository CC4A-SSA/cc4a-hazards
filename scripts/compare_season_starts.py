r"""Compare the rainy seasons of the ``onset`` stage with JRC ASAP crop phenology.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with rasterio --with matplotlib python \\
        scripts/compare_season_starts.py RUN_FILE ASAP_DIR SPAM_PHYS_AREA.csv OUT_PREFIX

Two ways of saying when a season starts (decision 0011):

- **A, rainfall onset** (stage ``onset``): from each year's daily rainfall, after Dunning,
  Black and Allan (2016). One or two seasons per cell, and a start in every year.
- **B, ASAP phenology** (JRC, version 5): from satellite greenness (FPAR), the mean
  growing season over many years. ``phenonseasons_v05.tif`` gives one or two seasons,
  ``phenos1_v05.tif`` and ``phenos2_v05.tif`` the start of each, as a dekad counted over
  three years (1 to 108); ``asap_mask_crop_v04.tif`` the share of cropland.

ASAP's pixels are gathered to the run's 0.05 degree cells, weighted by the cropland
mask: the share of cropland in pixels with two seasons, and the mean start of each
season (a circular mean, so that a start in late December and one in early January
average to about 1 January). Cells with less than 10 % cropland in ASAP are left out.

Compared, over cells where crops are grown, each cell counted by the physical area of
all crops in MapSPAM 2020:

1. how many seasons: one or two, by each source;
2. when they start: A's median onset over the years against B's start, matched season by
   season to the nearest start, in days.

Writes ``OUT_PREFIX.txt`` (the tables) and ``OUT_PREFIX.png`` (maps).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio
import zarr
from matplotlib.colors import BoundaryNorm, ListedColormap
from numpy.typing import NDArray
from rasterio.windows import from_bounds

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import BIANNUAL, NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage

MIN_CROP = 0.10
SURFACE, INK, MUTED = "#fcfcfb", "#1f1f1e", "#6b6b68"
Array = NDArray[np.float64]


def read_asap(
    path: Path, grid_bounds: tuple[float, float, float, float]
) -> tuple[Array, Array, Array]:
    """Return an ASAP raster over the box, with its pixel-centre latitudes and longitudes."""
    with rasterio.open(path) as source:
        window = (
            from_bounds(*grid_bounds, transform=source.transform).round_offsets().round_lengths()
        )
        data = source.read(1, window=window, masked=True).astype(np.float64).filled(np.nan)
        transform = source.window_transform(window)
    rows, cols = data.shape
    lons = transform.c + transform.a * (np.arange(cols) + 0.5)
    lats = transform.f + transform.e * (np.arange(rows) + 0.5)
    return data, lats, lons


def dekad_day(value: Array) -> Array:
    """Return the middle day of an ASAP dekad (1 to 108 over three years), 0 to 364."""
    dekad = (value - 1) % 36
    return dekad * 365 / 36 + 365 / 72


def to_cells(
    values: Array,
    weight: Array,
    lats: Array,
    lons: Array,
    cell_lats: Array,
    cell_lons: Array,
    res: float,
    how: str,
) -> Array:
    """Gather pixels to cells: a weighted mean, or a weighted circular mean of days."""
    rows = np.floor((cell_lats[0] + res / 2 - lats) / res).astype(int)
    cols = np.floor((lons - (cell_lons[0] - res / 2)) / res).astype(int)
    r, c = np.meshgrid(rows, cols, indexing="ij")
    inside = (r >= 0) & (r < cell_lats.size) & (c >= 0) & (c < cell_lons.size)
    ok = inside & np.isfinite(values) & (weight > 0)
    index = (r * cell_lons.size + c)[ok]
    w, v = weight[ok], values[ok]
    size = cell_lats.size * cell_lons.size
    total = np.bincount(index, w, size)
    with np.errstate(invalid="ignore", divide="ignore"):
        if how == "circular":
            angle = v / 365 * 2 * np.pi
            x = np.bincount(index, w * np.cos(angle), size)
            y = np.bincount(index, w * np.sin(angle), size)
            out = (np.arctan2(y, x) % (2 * np.pi)) / (2 * np.pi) * 365
        else:
            out = np.bincount(index, w * v, size) / total
    out[total == 0] = np.nan
    return np.asarray(out.reshape(cell_lats.size, cell_lons.size), dtype=np.float64)


def crop_area(path: Path, cell_lats: Array, cell_lons: Array) -> Array:
    """Return MapSPAM 2020 physical area of all crops, hectares, shared out to the cells."""
    step = 1 / 12
    lat_grid, lon_grid = np.meshgrid(cell_lats, cell_lons, indexing="ij")
    key = np.floor((90 - lat_grid) / step).astype(np.int64) * 10**6 + np.floor(
        (lon_grid + 180) / step
    ).astype(np.int64)
    keys, count = np.unique(key, return_counts=True)
    wanted = dict(zip(keys.tolist(), count.tolist(), strict=True))
    area: dict[int, float] = {}
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            k = int(np.floor((90 - float(row["y"])) / step)) * 10**6 + int(
                np.floor((float(row["x"]) + 180) / step)
            )
            if k in wanted:
                area[k] = sum(float(v) for name, v in row.items() if name.endswith("_a"))
    return np.vectorize(lambda k: area.get(int(k), 0.0) / wanted[int(k)])(key)


def circular_gap(a: Array, b: Array) -> Array:
    """Return a less b in days, wrapped to -182..182."""
    return (a - b + 182.5) % 365 - 182.5


def main(argv: list[str]) -> int:
    """Compare and report."""
    cfg = load_run(Path(argv[1]))
    asap_dir, spam, prefix = Path(argv[2]), Path(argv[3]), Path(argv[4])
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        print(f"run 'cc4a-hazards onset {argv[1]}' first", file=sys.stderr)
        return 3
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    cell_lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    cell_lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    regime = np.asarray(store.array_of(group, "regime")[:])
    onset = np.asarray(store.array_of(group, "onset")[:], dtype=np.float64)
    onset[onset == NO_DATE] = np.nan
    a_start = np.nanmedian(onset, axis=0) % 365  # (season, lat, lon)
    res = cfg.resolution_deg
    bounds = (
        cell_lons[0] - res / 2,
        cell_lats[-1] - res / 2,
        cell_lons[-1] + res / 2,
        cell_lats[0] + res / 2,
    )

    crop, lats, lons = read_asap(asap_dir / "asap_mask_crop_v04.tif", bounds)
    crop = np.where(np.isfinite(crop), crop, 0.0)
    crop = crop / 200 if np.nanmax(crop) > 100 else crop / 100
    nseasons, _, _ = read_asap(asap_dir / "phenonseasons_v05.tif", bounds)
    s1, _, _ = read_asap(asap_dir / "phenos1_v05.tif", bounds)
    s2, _, _ = read_asap(asap_dir / "phenos2_v05.tif", bounds)
    if not (nseasons.shape == s1.shape == crop.shape):
        raise SystemExit(
            f"ASAP rasters differ in shape: {nseasons.shape}, {s1.shape}, {crop.shape}"
        )
    crop_share = to_cells(crop, np.ones_like(crop), lats, lons, cell_lats, cell_lons, res, "mean")
    two_share = to_cells(
        (nseasons == 2).astype(float), crop, lats, lons, cell_lats, cell_lons, res, "mean"
    )
    b1 = to_cells(dekad_day(s1), crop, lats, lons, cell_lats, cell_lons, res, "circular")
    b2 = to_cells(
        np.where(nseasons == 2, dekad_day(s2), np.nan),
        crop,
        lats,
        lons,
        cell_lats,
        cell_lons,
        res,
        "circular",
    )
    weight = crop_area(spam, cell_lats, cell_lons)
    use = (crop_share >= MIN_CROP) & (weight > 0) & (regime > 0)
    w = np.where(use, weight, 0.0)
    a_two = regime == BIANNUAL
    ratio = np.asarray(store.array_of(group, "harmonic_ratio")[:], dtype=np.float64)
    b_two = two_share >= 0.5

    lines = [
        f"Run {cfg.name}: {int(use.sum())} cells with crops (ASAP cropland >= {MIN_CROP:.0%} "
        "and MapSPAM 2020 area), each counted by MapSPAM physical area of all crops.",
        "",
        "1. Number of seasons, share of crop area (%)",
        f"   {'':<22} {'ASAP: one':>10} {'ASAP: two':>10}",
    ]
    for label, a_mask in (("rainfall: one", ~a_two), ("rainfall: two", a_two)):
        cells = [100 * w[a_mask & ~b_two].sum() / w.sum(), 100 * w[a_mask & b_two].sum() / w.sum()]
        lines.append(f"   {label:<22} {cells[0]:>10.1f} {cells[1]:>10.1f}")
    agree = 100 * (w[a_two == b_two].sum()) / w.sum()
    lines.append(f"   agree on the number of seasons: {agree:.1f} % of crop area")
    lines.append("   with other cut-offs of the harmonic ratio (the stage uses 1.0):")
    for cut in (0.6, 0.7, 0.8, 0.9, 1.0, 1.2):
        two = (ratio > cut) & (regime > 0)
        share = 100 * w[two == b_two].sum() / w.sum()
        lines.append(
            f"     above {cut:.1f}: agree on {share:.1f} %, two seasons by rainfall on "
            f"{100 * w[two].sum() / w.sum():.1f} %"
        )

    lines += ["", "2. Start of season, rainfall onset (median over years) less ASAP start, days"]
    lines.append(
        f"   {'pair':<44} {'area %':>7} {'median':>7} {'25%':>6} {'75%':>6} {'|gap|<=30':>10}"
    )
    pairs = []
    a1, a2 = a_start[0], a_start[1]
    both_one = use & ~a_two & ~b_two
    pairs.append(("one season each: rainfall vs ASAP", both_one, circular_gap(a1, b1)))
    both_two = use & a_two & b_two
    g11, g22 = circular_gap(a1, b1), circular_gap(a2, b2)
    g12, g21 = circular_gap(a1, b2), circular_gap(a2, b1)
    straight = np.abs(g11) + np.abs(g22) <= np.abs(g12) + np.abs(g21)
    first = np.where(straight, g11, g12)
    second = np.where(straight, g22, g21)
    pairs.append(("two each: first rainfall season vs nearest", both_two, first))
    pairs.append(("two each: second rainfall season vs nearest", both_two, second))
    one_two = use & a_two & ~b_two
    nearest = np.where(
        np.abs(circular_gap(a1, b1)) <= np.abs(circular_gap(a2, b1)),
        circular_gap(a1, b1),
        circular_gap(a2, b1),
    )
    pairs.append(("rainfall two, ASAP one: nearer rainfall season", one_two, nearest))
    for label, mask, gap in pairs:
        ok = mask & np.isfinite(gap)
        if not ok.any():
            continue
        g, ww = gap[ok], w[ok]
        order = np.argsort(g)
        cum = np.cumsum(ww[order]) / ww.sum()
        q = [float(g[order][np.searchsorted(cum, p)]) for p in (0.5, 0.25, 0.75)]
        close = 100 * ww[np.abs(g) <= 30].sum() / ww.sum()
        share = 100 * ww.sum() / w.sum()
        lines.append(
            f"   {label:<44} {share:>7.1f} {q[0]:>+7.0f} {q[1]:>+6.0f} {q[2]:>+6.0f} {close:>9.0f}%"
        )
    text = "\n".join(lines)
    prefix.with_suffix(".txt").write_text(text + "\n", encoding="utf-8")
    print(text)

    fig, axes = plt.subplots(1, 3, figsize=(13, 5.2), dpi=140, facecolor=SURFACE)
    extent = (bounds[0], bounds[2], bounds[1], bounds[3])
    count = np.where(use, (a_two.astype(int) * 2 + b_two.astype(int)).astype(float), np.nan)
    colours = ("#d9d8d3", "#e0a458", "#3f84c8", "#1f5f8b")
    axes[0].imshow(
        count,
        extent=extent,
        cmap=ListedColormap(colours),
        norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], 4),
        interpolation="nearest",
    )
    axes[0].set_title(
        "Seasons: grey both one, orange ASAP two only,\n"
        "light blue rainfall two only, dark blue both two",
        loc="left",
        fontsize=8,
        color=INK,
    )
    steps = [-90, -60, -30, -10, 10, 30, 60, 90]
    diverging = (
        "#174a8c",
        "#3f84c8",
        "#7db4e6",
        "#b9d6ef",
        "#d9d8d3",
        "#f6c2b8",
        "#f08f80",
        "#d4543f",
        "#9c1f1b",
    )
    gap_one = np.where(both_one, circular_gap(a1, b1), np.where(both_two, first, np.nan))
    for ax, values, title in (
        (axes[1], gap_one, "First season: rainfall onset less ASAP start (days)"),
        (
            axes[2],
            np.where(both_two, second, np.nan),
            "Second season: rainfall onset less ASAP start (days)",
        ),
    ):
        image = ax.imshow(
            values,
            extent=extent,
            cmap=ListedColormap(diverging),
            norm=BoundaryNorm([-400, *steps, 400], 9),
            interpolation="nearest",
        )
        ax.set_title(title, loc="left", fontsize=8, color=INK)
        bar = fig.colorbar(image, ax=ax, orientation="horizontal", fraction=0.05, pad=0.08)
        bar.set_ticks(steps)
        bar.ax.tick_params(labelsize=7, colors=MUTED, length=0)
        bar.outline.set_visible(False)
    for ax in axes:
        ax.set_facecolor(SURFACE)
        ax.tick_params(labelsize=7, colors=MUTED, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    fig.text(
        0.01,
        0.01,
        "Cells with crops only (ASAP cropland >= 10 % and MapSPAM 2020 area). Decision 0011.",
        fontsize=7,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(prefix.with_suffix(".png"), facecolor=SURFACE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
