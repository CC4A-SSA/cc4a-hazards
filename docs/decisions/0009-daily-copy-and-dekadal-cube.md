# 0009 The daily copy and what the dekadal cube holds

**Status:** Proposed, 23 Nov 2026. Built as proposed, so that it can be tested on the Kenya runs. It fills in [decision 0002](0002-dekadal-cube.md), which set the idea of a dekadal cube that sums, and changes one point of the plan: `acquire` now keeps a copy.

## Context

Decision 0002 left open what exactly the cube stores. A review of the plan on 23 Nov 2026, and a first read of the two sources, settled most of it.

What the sources are (read from the stores on 23 Nov 2026):

- Both are Zarr version 3 cubes at 0.05°, with rows from north to south, a daily time axis from 1 Jan 1981, and chunks of 128 days by 300 by 300 cells.
- Both store **16-bit whole numbers in tenths of a unit**: tenths of a millimetre for rainfall, tenths of a degree Celsius for temperature. The source GeoTIFFs were rounded to that precision when the cubes were made.
- Rainfall is CHIRPS v3.0 daily (Funk et al. 2015 describe the CHIRPS method). The daily values are pentad totals split into days using ERA5 rainfall, the "rnl" version.
- Temperature is CHIRTS-ERA5 daily maximum. It is not the station-blended CHIRTS-daily of Verdin et al. (2020), which covers 1983 to 2016. It applies daily ERA5 variations to the monthly CHIRTS record (Funk et al. 2019), and its providers publish it as experimental.
- The temperature cube holds a few impossible values. Its own metadata reports readings above 91 °C in a sample year.

## Decision

### `acquire` keeps a checked copy of the daily data

The plan had `acquire` store nothing and every later stage read the remote cubes. Instead `acquire` writes `daily.zarr`: the two variables for the run's box and years, stored as the sources store them.

- The remote stores are read once per run. Rebuilding the dekadal cube for a new ladder needs no network.
- Indices that depend on the order of days (dry spells, runs of hot days) cannot come from a cube of sums. They will be computed from this copy.
- The copy is no larger than the cube it feeds: ten days of 16-bit temperature are 20 bytes per cell, and one dekad of counts on a 45-rung ladder is 45.

### Reading the remote stores

- Over plain HTTPS, at an address that contains the pinned commit. No special client is needed.
- At most 8 requests a second. The Hugging Face Hub allows 3,000 requests in five minutes without a token, which is 10 a second. An Africa copy is about 9,400 requests. A reply that says the limit was hit is waited out for one to four minutes before trying again.
- If the environment variable `HF_TOKEN` is set, it is sent to the Hub and nowhere else. A token raises the limit. It is never written or logged.
- An interrupted copy carries on from the blocks already on disk ([decision 0008](0008-stage-outputs.md)).
- A store whose array fills a missing chunk with anything other than its no-data value is refused. The Hub answers "not found" for a chunk that is all ocean, and the reader fills it in. If the fill were not "no data", a lost chunk would read as data.

### Values stay whole numbers

The pipeline reads the stored tenths and never converts them to floating point. A comparison with a threshold is then exact, sums are exact, and the data is a quarter of the size of 64-bit decoded values. Thresholds in the ladder must be multiples of 0.1 °C.

### Checks that stop the run

Carried over from the earlier reader, where each was added after a real failure:

| Check | Stops the run when |
|---|---|
| Layout | A store is not a (time, lat, lon) cube of 16-bit tenths on a regular grid, north to south, with a daily time axis |
| Units | Rainfall is not in mm or temperature not in degC |
| Window | The run's box is off the source lattice or outside it, or the coordinates at the computed position are not the expected ones |
| Days | Any day of the years asked for is absent |
| Empty day | A day has no data anywhere in the box |
| Constant mask | The cells that hold data differ from one day to another. A source chunk that failed to download reads as "no data", and this is how it is caught |
| Range | Rainfall is outside 0 to 1,500 mm a day, or temperature outside −25 to 62 °C. CHIRPS v3 holds real daily totals above 600 mm in tropical cyclones, so the rainfall limit is high |
| Too many impossible values | More than 1 in 1,000 values in a block of days is above 57 °C. That many is a wrong unit, not bad pixels. The run stops at the first such block |
| Repairs | More than 1 in 100,000 cell-days needed repair |
| Two masks | More than 2 % of cells hold data in one source and not the other |

`dekads` checks the copy it reads. `acquire` notes with each variable how many cells hold data. If a year of the copy shows a different number, a file of the copy has been lost or damaged, and `dekads` stops and says to run `acquire` again.

### Impossible temperatures are repaired and counted

A daily maximum above 57 °C is replaced by the median of the cells in the 5 by 5 window around it, on the same day, that hold data and are not themselves above 57 °C. The highest air temperature on record is 56.7 °C. The number repaired on each day is kept in the provenance record. This rule is carried over from the earlier pipeline unchanged.

### The cube's time step

Three dekads a month: days 1 to 10, 11 to 20, and 21 to the end of the month. That is 36 a year, with last dekads of 8 to 11 days. The time coordinate is the first day of the dekad. The review compared sums made this way with the Climate Hazards Center's own dekadal files for two dekads of 2021 and found them equal to within 0.5 mm.

### What the cube holds

| Variable | Meaning | Stored as |
|---|---|---|
| `rain_sum` | Rainfall total | tenths of mm, 32-bit |
| `rain_days` | Days with at least 1 mm | count |
| `rain_max` | Largest daily rainfall | tenths of mm, 16-bit |
| `rain_valid_days` | Days with rainfall data | count |
| `tmax_sum` | Sum of daily maximum temperature | tenths of °C, 32-bit |
| `tmax_max` | Highest daily maximum | tenths of °C, 16-bit |
| `tmax_valid_days` | Days with temperature data | count |
| `hot_days` | Days with maximum temperature above each rung of the ladder | count, one layer per rung |

- **Counts of valid days are stored**, so that a share of days can be computed and a gap is never read as "no heat" or "no rain". A cell with no valid day in a dekad holds "no data", not zero.
- **`tmax_sum` and `tmax_max`** give the mean temperature of any window and show at once whether a threshold can ever be reached in a place.
- **`rain_days` and `rain_max`** are kept for drought tiers that are still to be decided. A rain day has at least 1 mm.
- All of them add up over time, or are maxima, so any run of dekads is served by the stored steps.

### The ladder

Every half degree from 24 to 46 °C, 45 rungs.

- The placeholder ladder started at 30 °C. Fourteen of the sixteen crop profiles had a moderate threshold below that on 23 Nov 2026 ([decision 0007](0007-heat-windows.md)).
- The ladder is a run setting. A different one is a rebuild of the cube from the local copy, not from the remote stores.
- Crop thresholds that fall between half degrees (28.65, 29.3, 30.25, 31.3, 32.6 °C) are not on this ladder. Whether to round them or to add rungs for them is open point 2. `runs/kenya.yaml` carries the extra rungs so that the two can be compared.

### "Above" means strictly above

A day counts for a rung when its maximum is greater than the rung. A day at exactly the rung does not count. The review found that 0.6 to 0.9 % of cell-days in a Kenya sample sit exactly on a half-degree rung, so the choice is visible in the counts and is recorded here. It follows the wording of decisions 0006 and 0007 ("above").

## Not decided

1. **A warm offset in the temperature source.** Against the daily maxima of 15 Kenyan weather stations over 2015 to 2024, the cube is warmer at 14, by 2.8 °C on average. The offset is near zero at some highland stations and at Lodwar, and 4 to 6 °C on the coast. Part of it is the difference between a cell and a point, and part is how station maxima are reported, but 1.5 to 3.2 °C remains at flat inland stations on days with a reported maximum. Every count of hot days is too high where this holds, and the thresholds cannot be judged until it is dealt with. The offset is nearly the same in every month, so it sits in the product's long-term level, which comes from a climatology built on old station normals. The providers' own tests were of anomalies, and their one test of the level left out the stations that disagree most. An independent study found the same at Kisumu and not at seven stations elsewhere in Africa. Measured at 634 stations across sub-Saharan Africa, with three kinds of station data that agree with each other, the level is right over most of the continent (West, Central and Southern Africa are within 0.1 °C at the median) and wrong in a few places: about +1 °C in East Africa, with Kenya the worst country at +2.9 °C, and about −2 °C in Namibia. The Kenya cube was the hardest case. The comparison, the reading of the providers' documents and the choices are in [the daily sources](../data/daily-sources.md#against-weather-stations). The level is to be corrected: see [decision 0010](0010-correcting-the-temperature-level.md).
2. **Thresholds between half degrees: round them, or add rungs.** The reviewers disagreed.
    - *Round, and publish the rounded value.* The values between half degrees are midpoints of two other numbers, or lie inside the spread between varieties. A ladder with exact rungs has to be rebuilt whenever the threshold table or the severe point moves.
    - *Add rungs.* The sources hold tenths, so "above 28.65" is exactly "above 28.6", and a rung costs little to store. On the Kenya cube, rounding to the nearer half degree changes the count by 2 to 6 days a year on average ([Kenya heat check](../explanation/kenya-heat-check.md)).
    - A rebuild of the cube from the local copy takes seconds for Kenya and well under an hour for Africa, so the cost of exact rungs is small. The choice is about what is published, and it is not made.
3. **Missing days.** Both sources are complete today, so every dekad on land has all its days. The rule for a dekad with a missing day (scale the count up, or drop the season) is not needed yet and not set.
4. **Dry spells and runs of hot days.** Not in the cube. To come from the daily copy when a hazard needs them.
5. **Minimum temperature.** The temperature store also holds the daily minimum. It is not copied. It would be needed for night-temperature damage (decision 0007, limits) and for a daytime temperature (decision 0006, open point 3).
6. **Sharding for the Africa cube.** The cube is chunked one year by 256 by 256 cells, with one rung per chunk. A review measured the stored size as flat across chunk shapes, so the shape stands. For Africa that is about 80,000 small objects for `hot_days`. Zarr sharding would pack them into about 4,300. GDAL older than 3.13 cannot read a sharded array, so sharding would be a run setting, off by default. Not built.
7. **A faster reduction.** The dekad step uses numpy and takes the Africa box in bands of 256 rows, to keep memory near 4 GB per worker. A review estimated about three minutes per Africa year on one thread, and measured a compiled one-pass version at about half a minute. Not needed for Kenya. Not built.

## Tools

Decision 0001 planned dask for arrays and numba for fast kernels from this phase. Neither is used. The two stages are loops over blocks of days and over years, run on a small pool of threads, and numpy releases the processor lock while it works. That is enough at Kenya size, and the review judged it enough for Africa on one machine. xarray is used by the tests and the tutorials, to read the stores as a user would, and not yet by the stages.

Storage details:

- Zarr version 3. Two-byte and four-byte whole numbers are compressed with Blosc (Zstandard, level 5, byte shuffle); one-byte counts with Zstandard, level 5. The review measured byte shuffle as a fifth to a quarter smaller for the sums.
- Each store's metadata is gathered into one object, so opening it is one read.
- CF attributes: standard names where one exists, `cell_methods`, and `time_bnds` giving the first day of each dekad and the day after its last.

## Consequences

- A season index for any window and any rung is a sum of slices, as decision 0002 intended. It is exact.
- A window is resolved to whole dekads. A window edge can be up to five days off.
- The hot-day counts are only as good as the temperature source. Open point 1 comes before any result.
- A first test of the heat tiers on the Kenya cube is in [the Kenya heat check](../explanation/kenya-heat-check.md). With the day rules proposed in decision 0007 the tiers mostly separate places, not years.

## References

Looked up by DOI on Crossref on 23 Nov 2026 and the abstracts read. Each is cited only for what its abstract states.

- Funk C, Peterson P, Landsfeld M, Pedreros D, Verdin J, Shukla S, Husak G, Rowland J, Harrison L, Hoell A, Michaelsen J (2015). The climate hazards infrared precipitation with stations: a new environmental record for monitoring extremes. *Scientific Data* 2: 150066. <https://doi.org/10.1038/sdata.2015.66>
- Funk C, Peterson P, Peterson S, Shukla S, Davenport F, Michaelsen J, Knapp KR, Landsfeld M, Husak G, Harrison L, Rowland J, Budde M, Meiburg A, Dinku T, Pedreros D, Mata N (2019). A high-resolution 1983–2016 Tmax climate data record based on infrared temperatures and stations by the Climate Hazard Center. *Journal of Climate* 32(17): 5639-5658. <https://doi.org/10.1175/JCLI-D-18-0698.1>
- Verdin A, Funk C, Peterson P, Landsfeld M, Tuholske C, Grace K (2020). Development and validation of the CHIRTS-daily quasi-global high-resolution daily temperature data set. *Scientific Data* 7: 303. <https://doi.org/10.1038/s41597-020-00643-7>

What the two stores hold, and the statement that CHIRTS-ERA5 is experimental, come from the metadata of the stores themselves, read on 23 Nov 2026. How CHIRTS-ERA5 is made, what its providers tested and what an independent study found are set out, with what was read, in [the daily sources](../data/daily-sources.md#how-the-temperature-product-is-made).
