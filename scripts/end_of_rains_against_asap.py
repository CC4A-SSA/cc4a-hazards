r"""Compare the usual end of the rains with the end of the season in ASAP phenology.

Usage::

    CC4A_HAZARDS_DATA=... uv run --with rasterio --with matplotlib python \
        scripts/end_of_rains_against_asap.py RUN_FILE ASAP_DIR [NAME:LAT:LON ...]

Decision 0018. The cessation of the ``onset`` stage is the day rainfall falls back
below its yearly mean rate (Dunning et al. 2016). A crop goes on growing after it, on
water in the soil. ASAP's end of season (``phenoe1_v05.tif``, ``phenoe2_v05.tif``) is
when greenness has fallen back, which is nearer the end of the growing period.

For the first season, in cells where ASAP has at least 10 % cropland and both sources
have a season, the script prints the usual length of the rains (cessation less onset,
medians over the years), ASAP's length of season (end less start), and ASAP's end less
the usual cessation, all cells counted equally, and the same at the places named.
Writes nothing.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import zarr
from compare_season_starts import MIN_CROP, circular_gap, dekad_day, read_asap, to_cells

from cc4a_hazards import store
from cc4a_hazards.config import load_run
from cc4a_hazards.onset import NO_DATE
from cc4a_hazards.onset import STORE as ONSET_STORE
from cc4a_hazards.runner import is_complete, output_dir
from cc4a_hazards.stages import get_stage


def main(run_file: Path, asap_dir: Path, places: list[str]) -> None:
    cfg = load_run(run_file)
    directory = output_dir(cfg, get_stage("onset"))
    if not is_complete(directory):
        raise SystemExit(f"run the onset stage first: {directory} is not complete")
    group = zarr.open_group(directory / ONSET_STORE, mode="r")
    lats = np.asarray(store.array_of(group, "lat")[:], dtype=np.float64)
    lons = np.asarray(store.array_of(group, "lon")[:], dtype=np.float64)
    onset = np.asarray(store.array_of(group, "onset")[:, 0], dtype=np.float64)
    cessation = np.asarray(store.array_of(group, "cessation")[:, 0], dtype=np.float64)
    onset[onset == NO_DATE] = np.nan
    cessation[cessation == NO_DATE] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        start = np.nanmedian(onset, axis=0)
        end = np.nanmedian(cessation, axis=0)
        rains = np.nanmedian(cessation - onset, axis=0)
    res = cfg.resolution_deg
    box = (lons[0] - res / 2, lats[-1] - res / 2, lons[-1] + res / 2, lats[0] + res / 2)
    crop, a_lats, a_lons = read_asap(asap_dir / "asap_mask_crop_v04.tif", box)
    crop = np.where(np.isfinite(crop), crop, 0.0)
    crop = crop / 200 if np.nanmax(crop) > 100 else crop / 100
    share = to_cells(crop, np.ones_like(crop), a_lats, a_lons, lats, lons, res, "mean")
    s1, _, _ = read_asap(asap_dir / "phenos1_v05.tif", box)
    e1, _, _ = read_asap(asap_dir / "phenoe1_v05.tif", box)
    a_start = to_cells(dekad_day(s1), crop, a_lats, a_lons, lats, lons, res, "circular")
    a_end = to_cells(dekad_day(e1), crop, a_lats, a_lons, lats, lons, res, "circular")
    a_length = (a_end - a_start) % 365
    # ASAP's first season is matched to the rains only where the two start within 60 days.
    same = np.abs(circular_gap(a_start, start % 365)) <= 60
    later = circular_gap(a_end, end % 365)
    ok = (share >= MIN_CROP) & np.isfinite(later) & np.isfinite(rains) & same
    print(f"run {cfg.name}: {int(ok.sum()):,} cells with cropland and a first season in both")
    for label, values in (
        ("usual length of the rains, days", rains),
        ("ASAP length of season, days", a_length),
        ("ASAP end less the usual cessation, days", later),
    ):
        low, mid, high = np.percentile(values[ok], [25, 50, 75])
        print(f"  {label}: median {mid:.0f} (middle half {low:.0f} to {high:.0f})")
    for cut in (15, 30, 45):
        print(
            f"  ASAP ends more than {cut} days after the cessation: {(later[ok] > cut).mean():.0%}"
        )
    for place in places:
        name, lat, lon = place.split(":")
        r = int(np.abs(lats - float(lat)).argmin())
        c = int(np.abs(lons - float(lon)).argmin())
        print(
            f"  {name}: rains {rains[r, c]:.0f} days; ASAP season {a_length[r, c]:.0f} days; "
            f"ASAP end less cessation {later[r, c]:+.0f}"
        )


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
