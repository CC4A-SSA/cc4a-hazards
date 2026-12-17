# Stage outputs and provenance

## Where an output is

```text
$CC4A_HAZARDS_DATA/<run name>/<stage>/<key>/
```

`<key>` is the first 16 characters of the stage key. `cc4a-hazards info RUN_FILE` prints the key of each built stage, and each stage command prints the full path when it finishes. Why outputs are laid out this way is in [decision 0008](../decisions/0008-stage-outputs.md).

| Stage | Directory holds |
|---|---|
| `acquire` | `daily.zarr` and `provenance.json` |
| `acquire-tmin` | `tmin.zarr` and `provenance.json` |
| `tmax-offset` | `tmax_offset.zarr` and `provenance.json` |
| `dekads` | `dekads.zarr` and `provenance.json` |
| `onset` | `onset.zarr` and `provenance.json` |
| `calendar` | `calendar.zarr` and `provenance.json` |

Other names beside an output belong to a build in progress, or to one that was interrupted:

| Name | What it is |
|---|---|
| `<key>.partial-…` | A build in progress. If nothing is running, the next run removes it |
| `<key>.partial` and `<key>.partial.progress.json` | An interrupted `acquire` or `acquire-tmin`. The next run carries on from it |
| `<key>.forced` | A forced rebuild that has not finished. The next run carries it on |
| `<key>.lock` | A build is running. If none is, a build was killed: delete the file |

## The stores

Both are Zarr version 3, compressed with Zstandard, with the metadata gathered into one object so a store opens with one read. They follow the CF conventions: a `time` axis in days since 1980-01-01, `lat` and `lon` cell centres with rows from north to south, and a `spatial_ref` variable naming WGS 84.

`onset.zarr` has a `year` axis (season years) and a `season` axis (1 and 2): `regime`, `harmonic_ratio`, the climatological `mean_start` and `mean_end`, and for each year `onset`, `cessation` (days after 1 January of the season year, 16-bit) and `edge` (flags). `tmax_offset.zarr` has no time axis: one value per cell, as 32-bit floats in degC (`offset`, `se`, `se_station`; empty over the sea). The others store values as whole numbers in tenths, with a scale factor of 0.1. xarray applies the scale for you. `calendar.zarr` has no time axis either: a `season` axis and a `crop` axis, with days as 16-bit whole numbers. What each variable means is in [the daily sources](../data/daily-sources.md), [the dekadal cube](../data/dekadal-cube.md) and [the season calendar](../data/season-calendar.md).

## `provenance.json`

Written last. Its presence marks the output as finished.

| Field | Meaning |
|---|---|
| `stage`, `stage_version` | Which stage, and the version of its code |
| `stage_key` | The full key |
| `run` | Run name |
| `settings` | The settings this stage used |
| `settings_hash` | Hash of the whole settings file |
| `upstream` | Key of each stage this one read |
| `sources` | Each pinned source this stage read: `url`, `revision`, `store`, `variable` |
| `code_version` | Version of the package |
| `git_commit`, `git_dirty` | Commit of the code that ran, and whether it had uncommitted changes. Empty when the code is not in a git checkout with a commit |
| `created_utc` | When the output was finished |
| `libraries` | Versions of numpy, zarr, xarray and numcodecs |
| `details` | What the stage reports about its output |

`details` of `acquire`, for `rainfall` and for `tmax`: the source address, when the source was last updated, the number of days, first and last day, cells with and without data, smallest and largest value, the mean per day for each year, and the cells repaired on each day. Then the number of cells that hold data in one source only, and the size on disk.

`details` of `acquire-tmin`: the same for `tmin`, and the number of cells that hold minimum or maximum temperature only.

`details` of `dekads`: the number of dekads, the ladder and the degree-day bases, the offset moved and its median, the number of cell-days whose minimum is above the maximum, the size on disk and the time taken.

`details` of `tmax-offset`: whether a correction was set; if so, the number of stations, what was fitted (the ridge penalty, the share of variance the regression explains, the spread and range of the kriging, the noise, any warning from the fit), the largest difference between the values worked out here and the station table at stations inside the box, the median and the 5th and 95th percentiles of the offset, the range of the standard error and the time taken.

`details` of `calendar`: the years of onsets and the number a usual onset needs, the cells with a first and a second season, the SHA-256 of the methods table, and for each crop the cells with a cycle, the median and the 5th and 95th percentile of its length, and the cells by rule.

`details` of `onset`: the season years, the number of cells by regime (dry, one season, two, no data), the share of season-years with an onset and the share in which no season began, and the time taken.

`details` of `dekads`: the median offset that was subtracted, the number of dekads, first and last dekad, the ladder, the largest number of valid days in a dekad, the size on disk and the time taken.

The record is the `Provenance` class in the [Python API](api.md#provenance).
