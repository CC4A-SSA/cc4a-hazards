# The pipeline

## The question

For each crop and place: in what share of growing seasons does drought or heat reach a damaging level, and how much production does that put at risk? This is the baseline, without adaptation practices.

## Scope of the first version

- **Observed climate**: CHIRPS v3 daily rainfall and CHIRTS-ERA5 daily maximum temperature, both at 0.05°.
- **Two hazards**: drought, as the season rainfall total below a crop limit; heat, as the number of days with maximum temperature above a threshold, at three severities. The days are counted in the crop's heat window: flowering to the end of grain filling for crops grown for their seed, the whole season for roots and tubers. See [decision 0007](../decisions/0007-heat-windows.md).
- **Crops first.** Exposure is MapSPAM 2020 production.

Climate projections, livestock heat and a water-balance drought index come later.

## Stages

| Stage | Does | Output |
|---|---|---|
| `acquire` | Copies the two pinned cubes for the run's box and years, and checks them | daily copy |
| `acquire-tmin` | Copies the pinned minimum temperature for the same box and years, and checks it (decision 0015) | daily copy of minimum temperature |
| `tmax-offset` | Estimates the offset of the temperature source in every cell from station offsets (decision 0010) | offset layer |
| `dekads` | Reduces daily data to ten-day steps, temperature corrected by the offset, with degree days from the day's minimum and maximum | dekadal cube |
| `onset` | Finds each cell's rainy seasons and their onset and cessation in every year (decision 0011) | onset cube |
| `calendar` | Per cell and crop: usual season start, cycle length, number of seasons, weight per season, and the rule behind each length (decisions 0013, 0016, 0017) | season calendar |
| `seasons` | Sums the dekadal cube over each season window, per year | index cube |
| `probability` | Classifies each season by severity, takes the frequency over years, combines seasons by weight | probability cube |
| `exposure` | Probability × production | expected-loss rasters |
| `admin` | Totals by administrative unit | tables |
| `publish` | Release checks, version records, upload | published files |

## Two ideas the design rests on

**A dekadal cube that sums.** A rainfall total is a sum over days. A count of hot days is a sum over days. So the daily data is reduced once to ten-day steps: the rainfall sum, and the count of days above each temperature in a ladder. Any season window at any threshold is then a sum of slices. See [decision 0002](../decisions/0002-dekadal-cube.md), and [decision 0009](../decisions/0009-daily-copy-and-dekadal-cube.md) for what the cube holds.

**Whole numbers, not decimals.** The sources store tenths of a millimetre and tenths of a degree as whole numbers. The pipeline keeps them that way, so a comparison with a threshold is exact.

**Named dimensions.** Crop, season, year and severity are dimensions of a cube, not fields packed into a file name. See [decision 0003](../decisions/0003-named-dimensions.md).

## Storage

| Layer | Format |
|---|---|
| Daily sources | Zarr, read remotely at a pinned revision, once per run |
| Daily copy and working data | Zarr version 3, compressed and chunked, on the machine's data directory |
| Published rasters | Cloud-optimised GeoTIFF |
| Published tables | Parquet |

## Provenance

Every stage output ends with a provenance record: the stage and its key, the settings it used, the code version and commit, the time, the revision of each source, and what the stage's checks found. See [stage outputs](../reference/outputs.md) and [decision 0008](../decisions/0008-stage-outputs.md).

## Rerunning

A stage's output is identified by a key made from the settings that stage uses, the source revisions and the keys of the stages it reads. Run a stage twice and the second run does nothing. Change the temperature ladder and only the dekadal cube is rebuilt. An output is built under a temporary name and renamed when complete, so a stage that fails leaves nothing behind.

## Versions

Code has semantic versions and a changelog. Data releases are dated (for example `v2026.12`) and each names the code version that made it.

## Phases

| Phase | Delivers |
|---|---|
| 0 | The scaffold. Done |
| 1 | `acquire`, `acquire-tmin`, `tmax-offset` and `dekads`. Built and run for Kenya. The temperature source was checked against stations across sub-Saharan Africa and is corrected (decision 0010). Still to do: the Africa run and a parity test against the R pipeline |
| 2 | `onset` built and run for Kenya, checked against ASAP phenology. `calendar` built as a first version: maize by thermal time, most other crops on one length everywhere. Still to do: the country table of cycle lengths, season weights from statistics, perennial crops |
| 3 | `seasons` and `probability`, maize first |
| 4 | `exposure` and `admin` |
| 5 | `publish` and the first data release |
