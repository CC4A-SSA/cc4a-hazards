r"""Compare planting dates of field trials with the rainfall onset and with ASAP.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with pyarrow --with pandas --with rasterio \
        --with matplotlib python scripts/planting_dates_against_onset.py \
        RUN_FILE ERA_COMPILED.parquet ASAP_DIR

Decision 0019, point 4: which source of season start sits closer to the dates on
which crops were sown? The dates are those of field trials in ERA (release 2026.1,
``era_compiled.parquet``, CC BY 4.0), read and not changed.

A planting event is one site and one planting date. It is used if:

- the site lies in the run's box, in a cell with a rainy season, and its location is
  known to within 10 km (``Buffer``);
- planting is given to within 7 days (``Plant.End`` less ``Plant.Start``; the middle of
  the range is taken), and is not a single date on the first of a month, which is how
  a date known only to the month can be entered;
- neither the control nor the treatment was irrigated, and the crop is a cereal or a
  legume;
- it falls in a year the ``onset`` stage covers.

Each event is compared with five season starts at its cell:

1. **the rainfall onset of that year** (stage ``onset``);
2. **the median of the years' rainfall onsets**, the usual onset of decision 0016;
3. **the mean of the years' rainfall onsets**;
4. **the start of the season in the mean annual cycle of rainfall** (``mean_start``);
5. **the start of season of JRC ASAP phenology** (version 5), gathered to the cell as
   in ``compare_season_starts.py``, weighted by ASAP cropland where the cell has any.

Where a source has two seasons, the event is compared with the nearer. A gap is
planting less season start, in days: positive means sown after the start. The table
gives the median gap, the median size of the gap, and the share of events within 15
and 30 days, over events and over sites (each site's median gap counted once). Then,
for the events that have every source, the share for which each source is the nearest.
Last, the gaps of the median rainfall onset and of ASAP by the usual length of the
cell's first rainy season (cessation less onset, medians over the years).

Trials are not farmers' fields: a trial may be sown to a plan. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import zarr
from compare_season_starts import circular_gap, dekad_day, read_asap, to_cells
from numpy.typing import NDArray

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage

MAX_RANGE_DAYS = 7
MAX_BUFFER_M = 10_000
LENGTH_BANDS = ((0, 90), (90, 150), (150, 210), (210, 366))
GROUPS = ("Cereals", "Legumes")
COLUMNS = (
    "Code",
    "Country",
    "Site.ID",
    "Latitude",
    "Longitude",
    "Buffer",
    "Plant.Start",
    "Plant.End",
    "Irrigation.C",
    "Irrigation.T",
    "Product.Simple",
    "Product.Subtype",
)
SOURCES = (
    "rainfall onset, that year",
    "rainfall onset, median",
    "rainfall onset, mean",
    "rainfall, mean annual cycle",
    "ASAP start of season",
)
Array = NDArray[np.float64]


def read_events(path: Path, box: tuple[float, float, float, float]) -> pd.DataFrame:
    """Return the planting events of ERA inside a box: one row per site and date."""
    table = pq.read_table(path, columns=list(COLUMNS))
    columns = {}
    for name in COLUMNS:
        column = table[name]
        if pa.types.is_string(column.type) or pa.types.is_large_string(column.type):
            raw = column.cast(pa.binary()).to_pylist()
            columns[name] = [None if v is None else v.decode("utf-8", "replace") for v in raw]
        else:
            columns[name] = column.to_pandas()
    rows = pd.DataFrame(columns)
    west, south, east, north = box
    rows = rows[
        rows.Longitude.between(west, east)
        & rows.Latitude.between(south, north)
        & rows["Plant.Start"].notna()
    ].copy()
    start = pd.to_datetime(rows["Plant.Start"])
    end = pd.to_datetime(rows["Plant.End"]).fillna(start)
    width = (end - start).dt.days
    month_only = (width == 0) & (start.dt.day == 1)
    counts = {
        "rows with a planting date in the box": len(rows),
        "planting known to within 7 days": int(((width >= 0) & (width <= MAX_RANGE_DAYS)).sum()),
    }
    keep = (width >= 0) & (width <= MAX_RANGE_DAYS) & ~month_only
    keep &= ~rows["Irrigation.C"].astype(bool) & ~rows["Irrigation.T"].astype(bool)
    keep &= rows["Product.Subtype"].isin(GROUPS)
    keep &= rows.Buffer.fillna(np.inf) <= MAX_BUFFER_M
    rows = rows[keep]
    rows["planted"] = (start[keep] + (end[keep] - start[keep]) / 2).dt.normalize()
    counts["rows kept"] = len(rows)
    events = rows.drop_duplicates(["Site.ID", "Latitude", "Longitude", "planted"]).reset_index(
        drop=True
    )
    counts["planting events"] = len(events)
    for label, count in counts.items():
        print(f"  {label}: {count:,}")
    return events


def nearer(planted: Array, starts: Array) -> Array:
    """Return planting less the nearer of a cell's season starts, wrapped round the year."""
    gaps = circular_gap(planted[None], starts % 365)
    size = np.where(np.isfinite(gaps), np.abs(gaps), np.inf)
    pick = size.argmin(axis=0)
    out: Array = np.take_along_axis(gaps, pick[None], axis=0)[0]
    return out


def yearly_gap(day: Array, year: NDArray[np.int64], onset: Array, years: Array) -> Array:
    """Return planting less the nearest rainfall onset of the same or the year before.

    ``onset`` holds, per event, days after 1 January of each season year: ``(year, season, event)``.
    """
    best = np.full(day.size, np.nan)
    for back in (0, 1):
        index = np.searchsorted(years, year - back)
        ok = (index < years.size) & (years[np.minimum(index, years.size - 1)] == year - back)
        for season in range(onset.shape[1]):
            start = onset[np.minimum(index, years.size - 1), season, np.arange(day.size)]
            gap = np.where(ok, day + 365 * back - start, np.nan)
            closer = np.isfinite(gap) & (~np.isfinite(best) | (np.abs(gap) < np.abs(best)))
            best = np.where(closer, gap, best)
    return best


def report(gaps: dict[str, Array], sites: NDArray[np.object_]) -> None:
    """Print how far each source sits from the planting dates."""
    print(
        f"  {'source':<30} {'events':>6} {'sites':>5} {'median':>7} {'size':>5} "
        f"{'<=15 d':>6} {'<=30 d':>6} | by site: {'median':>6} {'size':>5} {'<=30 d':>6}"
    )
    for name, gap in gaps.items():
        ok = np.isfinite(gap)
        by_site = pd.Series(gap[ok]).groupby(sites[ok]).median().to_numpy()
        print(
            f"  {name:<30} {int(ok.sum()):>6,} {by_site.size:>5} {np.median(gap[ok]):>+7.0f} "
            f"{np.median(np.abs(gap[ok])):>5.0f} {(np.abs(gap[ok]) <= 15).mean():>6.0%} "
            f"{(np.abs(gap[ok]) <= 30).mean():>6.0%} |          "
            f"{np.median(by_site):>+6.0f} {np.median(np.abs(by_site)):>5.0f} "
            f"{(np.abs(by_site) <= 30).mean():>6.0%}"
        )
    every = np.all([np.isfinite(g) for g in gaps.values()], axis=0)
    fixed = [name for name in gaps if name != SOURCES[0]]
    sizes = np.abs(np.stack([gaps[name][every] for name in fixed]))
    winner = sizes.argmin(axis=0)
    print(f"  nearest of the four fixed sources, {int(every.sum()):,} events with all of them:")
    for k, name in enumerate(fixed):
        print(f"    {name}: {(winner == k).mean():.0%}")
    pair = np.abs(gaps[SOURCES[1]][every]) - np.abs(gaps[SOURCES[4]][every])
    print(
        f"  median rainfall onset nearer than ASAP in {(pair < 0).mean():.0%} of events, "
        f"ASAP nearer in {(pair > 0).mean():.0%}, the same in {(pair == 0).mean():.0%}"
    )


def main(run_file: Path, era: Path, asap_dir: Path) -> None:
    cfg = load_run(run_file)
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        raise SystemExit(f"run the onset stage first: {directory} is not complete")
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    years = np.asarray(store.array_of(group, "year")[:], dtype=np.int64)
    onset = np.asarray(store.array_of(group, "onset")[:], dtype=np.float64)
    onset[onset == NO_DATE] = np.nan
    cessation = np.asarray(store.array_of(group, "cessation")[:, 0], dtype=np.float64)
    cessation[cessation == NO_DATE] = np.nan
    climatology = np.asarray(store.array_of(group, "mean_start")[:], dtype=np.float64)
    climatology[climatology == NO_DATE] = np.nan
    res = cfg.resolution_deg
    box = (lons[0] - res / 2, lats[-1] - res / 2, lons[-1] + res / 2, lats[0] + res / 2)

    print(f"run {cfg.name}: ERA planting events")
    events = read_events(era, box)
    row = np.floor((lats[0] + res / 2 - events.Latitude.to_numpy()) / res).astype(int)
    col = np.floor((events.Longitude.to_numpy() - (lons[0] - res / 2)) / res).astype(int)
    row, col = np.clip(row, 0, lats.size - 1), np.clip(col, 0, lons.size - 1)
    planted = pd.to_datetime(events.planted)
    year = planted.dt.year.to_numpy()
    day = (planted.dt.dayofyear.to_numpy() - 1).astype(np.float64)
    at = onset[:, :, row, col]  # (year, season, event)
    seasonal = np.isfinite(at).any(axis=(0, 1)) & (year >= years[0]) & (year <= years[-1])
    print(f"  in a cell with a rainy season, {years[0]} to {years[-1]}: {int(seasonal.sum()):,}")

    crop, a_lats, a_lons = read_asap(asap_dir / "asap_mask_crop_v04.tif", box)
    crop = np.where(np.isfinite(crop), crop, 0.0)
    nseasons, _, _ = read_asap(asap_dir / "phenonseasons_v05.tif", box)
    s1, _, _ = read_asap(asap_dir / "phenos1_v05.tif", box)
    s2, _, _ = read_asap(asap_dir / "phenos2_v05.tif", box)
    s2 = np.where(nseasons == 2, dekad_day(s2), np.nan)
    asap = []
    for values in (dekad_day(s1), s2):
        weighted = to_cells(values, crop, a_lats, a_lons, lats, lons, res, "circular")
        plain = to_cells(values, np.ones_like(crop), a_lats, a_lons, lats, lons, res, "circular")
        asap.append(np.where(np.isfinite(weighted), weighted, plain)[row, col])

    with np.errstate(invalid="ignore"), np.testing.suppress_warnings() as quiet:
        quiet.filter(RuntimeWarning)
        median, mean = np.nanmedian(at, axis=0), np.nanmean(at, axis=0)
    gaps = {
        SOURCES[0]: yearly_gap(day, year, at, years),
        SOURCES[1]: nearer(day, median),
        SOURCES[2]: nearer(day, mean),
        SOURCES[3]: nearer(day, climatology[:, row, col]),
        SOURCES[4]: nearer(day, np.stack(asap)),
    }
    gaps = {name: np.where(seasonal, gap, np.nan) for name, gap in gaps.items()}
    site = (
        events["Site.ID"].fillna("")
        + events.Latitude.round(3).astype(str)
        + events.Longitude.round(3).astype(str)
    ).to_numpy()
    print("all cereals and legumes:")
    report(gaps, site)
    with np.errstate(invalid="ignore"), np.testing.suppress_warnings() as quiet:
        quiet.filter(RuntimeWarning)
        length = np.nanmedian(cessation[:, row, col] - at[:, 0], axis=0)
    print(
        "by the usual length of the first rainy season (events; median gap, share within 30 days):"
    )
    for low, high in LENGTH_BANDS:
        band = seasonal & (length >= low) & (length < high)
        if band.sum() < 10:
            continue
        parts = []
        for name in (SOURCES[1], SOURCES[4]):
            gap = gaps[name][band]
            gap = gap[np.isfinite(gap)]
            parts.append(f"{name} {np.median(gap):+.0f}, {(np.abs(gap) <= 30).mean():.0%}")
        print(f"  {low} to {high} days: {int(band.sum()):,} events; " + "; ".join(parts))
    maize = (events["Product.Simple"] == "Maize").to_numpy()
    if maize.sum() >= 30:
        print("maize only:")
        report({name: np.where(maize, gap, np.nan) for name, gap in gaps.items()}, site)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
