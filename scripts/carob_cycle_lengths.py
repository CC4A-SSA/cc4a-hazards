"""Planting-to-harvest days from CAROB trials, by crop and country, with each dataset's licence.

The CAROB half of the country table of trial medians (decision 0013). Reads the
agronomy and crop-variety files of the CC-licensed CAROB bundle, keeps trials in
sub-Saharan Africa with a day-exact planting and harvest date (or a stated number of
days to harvest), and summarises them by crop and country:

- a season-site is one dataset, place (coordinates to 0.01 degree, else the trial or
  site name) and planting month; its length is the median of its plots;
- the crop-country length is the median of its season-sites' lengths.

It also writes one row per season-site, with its coordinates (the median of its
plots'), first planting date and licence (``carob_site_seasons.csv``), so that
zones can be attached to it.

The ERA half, the pooling (a trial in both counted once), the harvest gap and the
10-season-site rule of decision 0013 are not applied here.

Datasets under ND licences are left out (decision 0013). Datasets under non-commercial
licences are kept (Pete, 13 Dec 2026: "Keep, record") and listed in a second table, for
the licence register.

Usage:
    uv run python -I scripts/carob_cycle_lengths.py EXTRACTED_DIR OUT_DIR

EXTRACTED_DIR holds the bundle's ``carob_agronomy_latest-cc.csv``,
``carob_varieties_*_latest-cc.csv`` and their ``_metadata`` files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

SSA = {
    "Angola", "Benin", "Botswana", "Burkina Faso", "Burundi", "Cameroon", "Cape Verde",
    "Central African Republic", "Chad", "Comoros", "Congo",
    "Democratic Republic of the Congo", "Côte d'Ivoire", "Djibouti", "Equatorial Guinea",
    "Eritrea", "Eswatini", "Ethiopia", "Gabon", "Gambia", "Ghana", "Guinea", "Guinea-Bissau",
    "Kenya", "Lesotho", "Liberia", "Madagascar", "Malawi", "Mali", "Mauritania", "Mauritius",
    "Mozambique", "Namibia", "Niger", "Nigeria", "Rwanda", "Sao Tome and Principe", "Senegal",
    "Seychelles", "Sierra Leone", "Somalia", "South Africa", "South Sudan", "Sudan",
    "Tanzania", "Togo", "Uganda", "Zambia", "Zimbabwe",
}  # fmt: skip
COLUMNS = [
    "dataset_id", "country", "crop", "latitude", "longitude", "site", "location",
    "trial_id", "planting_date", "harvest_date", "harvest_days",
]  # fmt: skip
MIN_DAYS, MAX_DAYS = 30, 400
"""Lengths outside this span are taken as entry errors and dropped."""
DAY = r"^\d{4}-\d{2}-\d{2}$"


def is_nd(licence: str) -> bool:
    return "-ND" in licence.upper()


def is_nc(licence: str) -> bool:
    return "-NC" in licence.upper()


def read_trials(folder: Path) -> pd.DataFrame:
    frames = []
    for path in sorted(folder.glob("carob_*_latest-cc.csv")):
        if not (path.name.startswith("carob_agronomy") or path.name.startswith("carob_varieties")):
            continue
        head = pd.read_csv(path, nrows=0).columns
        use = [c for c in COLUMNS if c in head]
        frame = pd.read_csv(path, usecols=use, dtype=str, low_memory=False)
        frame["file"] = path.name
        frames.append(frame)
    trials = pd.concat(frames, ignore_index=True)
    for column in COLUMNS:
        if column not in trials:
            trials[column] = pd.NA
    return trials


def read_licences(folder: Path) -> pd.DataFrame:
    frames = [
        pd.read_csv(p, usecols=["dataset_id", "license", "data_citation"], dtype=str)
        for p in sorted(folder.glob("carob_*_latest_metadata-cc.csv"))
    ]
    return pd.concat(frames).drop_duplicates("dataset_id").set_index("dataset_id")


def lengths(trials: pd.DataFrame) -> pd.DataFrame:
    t = trials[trials["country"].isin(SSA) & trials["crop"].notna()].copy()
    planted = t["planting_date"].fillna("")
    harvested = t["harvest_date"].fillna("")
    exact = planted.str.match(DAY) & harvested.str.match(DAY)
    days = pd.Series(float("nan"), index=t.index)
    days[exact] = (
        pd.to_datetime(harvested[exact], errors="coerce")
        - pd.to_datetime(planted[exact], errors="coerce")
    ).dt.days
    stated = pd.to_numeric(t["harvest_days"], errors="coerce")
    use_stated = days.isna() & stated.notna() & planted.str.match(r"^\d{4}-\d{2}")
    days[use_stated] = stated[use_stated]
    t["days"] = days
    t["from"] = "dates"
    t.loc[use_stated, "from"] = "harvest_days"
    t = t[t["days"].between(MIN_DAYS, MAX_DAYS)].copy()
    lat = pd.to_numeric(t["latitude"], errors="coerce").round(2).astype(str)
    lon = pd.to_numeric(t["longitude"], errors="coerce").round(2).astype(str)
    named = t["site"].fillna(t["location"]).fillna(t["trial_id"]).fillna("")
    t["place"] = (lat + "," + lon).where(lat != "nan", named)
    t["lat"] = pd.to_numeric(t["latitude"], errors="coerce")
    t["lon"] = pd.to_numeric(t["longitude"], errors="coerce")
    t["month"] = t["planting_date"].str.slice(0, 7)
    t["crop"] = t["crop"].str.replace(" ", "_").replace({"sweetpotato": "sweet_potato"})
    return t


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    licences = read_licences(args.folder)
    t = lengths(read_trials(args.folder))
    t["license"] = t["dataset_id"].map(licences["license"]).fillna("")
    dropped_nd = sorted(set(t.loc[t["license"].map(is_nd), "dataset_id"]))
    t = t[~t["license"].map(is_nd)]

    keys = ["crop", "country", "dataset_id", "place", "month"]
    sites = t.groupby(keys, dropna=False).agg(
        days=("days", "median"),
        plots=("days", "size"),
        lat=("lat", "median"),
        lon=("lon", "median"),
        planted=("planting_date", "min"),
    )
    sites = sites.reset_index()
    per_site = sites.assign(license=sites["dataset_id"].map(licences["license"]))
    per_site.drop(columns=["place"]).to_csv(
        args.out / "carob_site_seasons.csv", index=False, float_format="%.4f"
    )
    table = (
        sites.groupby(["crop", "country"])
        .agg(
            median_days=("days", "median"),
            q25_days=("days", lambda s: s.quantile(0.25)),
            q75_days=("days", lambda s: s.quantile(0.75)),
            season_sites=("days", "size"),
            datasets=("dataset_id", "nunique"),
            plots=("plots", "sum"),
        )
        .reset_index()
        .sort_values(["crop", "country"])
    )
    table.to_csv(args.out / "carob_cycle_lengths.csv", index=False, float_format="%.1f")

    sites["license"] = sites["dataset_id"].map(licences["license"])
    nc = sites[sites["license"].fillna("").map(is_nc)]
    nc_table = (
        nc.groupby(["dataset_id", "license"])
        .agg(
            crops=("crop", lambda s: ";".join(sorted(set(s)))),
            countries=("country", lambda s: ";".join(sorted(set(s)))),
            season_sites=("days", "size"),
        )
        .reset_index()
    )
    nc_table["citation"] = nc_table["dataset_id"].map(licences["data_citation"])
    nc_table.to_csv(args.out / "carob_nc_datasets.csv", index=False)

    record = {
        "rows_with_length": len(t),
        "from_dates": int((t["from"] == "dates").sum()),
        "from_harvest_days": int((t["from"] == "harvest_days").sum()),
        "season_sites": len(sites),
        "datasets": int(sites["dataset_id"].nunique()),
        "nc_datasets": len(nc_table),
        "nc_season_sites": len(nc),
        "nd_datasets_left_out": dropped_nd,
        "licences": sites.drop_duplicates("dataset_id")["license"].value_counts().to_dict(),
        "sha256": {
            p.name: hashlib.sha256((args.out / p.name).read_bytes()).hexdigest()
            for p in (
                Path("carob_cycle_lengths.csv"),
                Path("carob_nc_datasets.csv"),
                Path("carob_site_seasons.csv"),
            )
        },
    }
    (args.out / "carob_cycle_lengths.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({k: v for k, v in record.items() if k != "sha256"}, indent=2))


if __name__ == "__main__":
    main()
