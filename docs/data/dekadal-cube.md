# The dekadal cube

`dekads.zarr` is what the `dekads` stage builds. It holds rainfall, maximum and minimum temperature and degree days reduced to ten-day steps, in a form that can be summed: the value for any season is a sum of steps. Why it is built this way is in decisions [0002](../decisions/0002-dekadal-cube.md), [0009](../decisions/0009-daily-copy-and-dekadal-cube.md) and [0015](../decisions/0015-degree-days.md).

## Dimensions

| Dimension | Meaning |
|---|---|
| `time` | The first day of each dekad. Three dekads a month: days 1 to 10, 11 to 20, 21 to the end. 36 a year |
| `lat`, `lon` | Cell centres in degrees, WGS 84. Rows run from north to south |
| `threshold` | The rungs of the temperature ladder, in °C |
| `base` | The base temperatures of the degree days, in °C. Absent if the run sets none |

`time_bnds` gives the first day of each dekad and the day after its last, so the length of a dekad (8 to 11 days) can be read from the store.

## Variables

| Variable | Meaning | Units | No data |
|---|---|---|---|
| `rain_sum` | Rainfall total in the dekad | mm | where no day had data |
| `rain_days` | Days with at least 1 mm of rain | days | where no day had data |
| `rain_max` | Largest daily rainfall in the dekad | mm | where no day had data |
| `rain_valid_days` | Days with rainfall data | days | never: 0 over sea |
| `tmax_sum` | Sum of the daily maximum temperatures | °C | where no day had data |
| `tmax_max` | Highest daily maximum in the dekad | °C | where no day had data |
| `tmax_valid_days` | Days with temperature data | days | never: 0 over sea |
| `hot_days` | Days with maximum temperature above each rung. Has the extra dimension `threshold` | days | where no day had data |
| `tmin_sum` | Sum of the daily minimum temperatures | °C | where no day had data |
| `tmin_valid_days` | Days with minimum temperature data | days | never: 0 over sea |
| `degree_days` | Degree days above each base temperature. Has the extra dimension `base` | °C·d | where no day had both temperatures |

- Sums and maxima are stored as whole tenths with a scale factor of 0.1. Software that follows the CF conventions (xarray, GDAL) gives you millimetres and degrees.
- **Above means strictly above.** A day at exactly 30.0 °C is not counted at the 30 °C rung.
- The mean maximum temperature of a dekad is `tmax_sum / tmax_valid_days`.
- A share of hot days is `hot_days / tmax_valid_days`. Use the valid-day count, not ten: dekads have 8 to 11 days.
- The mean temperature of a dekad is `(tmax_sum + tmin_sum) / (2 * tmax_valid_days)`.
- **Degree days count the warm hours of each day, not the whole day.** Temperature within a day is taken to follow one sine wave between the minimum and the maximum. The degree days of the day are the mean, over the day, of the temperature above the base. A day from 20 to 32 °C has 0.35 degree days above 30 °C, not 2. They are stored as whole hundredths with a scale factor of 0.01.
- **Degree days between two temperatures are a difference.** Those between 8 and 30 °C are `degree_days` at base 8 less `degree_days` at base 30.
- Maximum and minimum temperature are both corrected by the cell's offset before anything is summed ([decision 0015](../decisions/0015-degree-days.md)).

## Using it

Sum over the dekads of a window. For a count of days in a window, sum `hot_days`. For a share, divide by the sum of `tmax_valid_days` over the same dekads.

```python
import xarray as xr

cube = xr.open_zarr("dekads.zarr")
window = cube.sel(time=slice("2022-03-21", "2022-06-10"))
days_above_33 = window.hot_days.sel(threshold=33).sum("time")
share_above_33 = days_above_33 / window.tmax_valid_days.sum("time")
degree_days_above_30 = window.degree_days.sel(base=30).sum("time")
```

For exact whole-number arithmetic on large areas, open with `mask_and_scale=False`. Sums and maxima are then in tenths, and no-data cells hold the fill value given in each variable's attributes.

What it cannot answer: anything that depends on the order of days within a dekad, such as the longest dry spell or a run of hot days. Those come from the daily copy.

## Size and time

Measured on 23 Nov 2026 on a laptop with 16 cores, from the provenance records of the two runs.

| Run | Years | Rungs | Daily copy | Dekadal cube | `acquire` | `dekads` |
|---|---|---|---|---|---|---|
| `kenya-smoke` | 3 | 45 | 42 MB, 28 files | 26 MB, 176 files | 22 s | 1.2 s |
| `kenya` | 45 | 50 | 627 MB, 268 files | 422 MB, 2,585 files | 267 s | 15 s |
| `east-africa-smoke` | 3 | 45 | 136 MB | 82 MB | 73 s | 4.7 s |

The Kenya runs cover 210 by 170 cells, of which about 33,000 are land. `east-africa-smoke` covers 360 by 340 cells, about 107,000 of them land, and spans three chunks of the sources in each direction. It is there to test reads of many chunks at once and the row bands of the dekad step. Its peak memory was 1.1 GB for `acquire` and 3.3 GB for `dekads`.

Measured again on 9 Dec 2026, with minimum temperature and six degree-day bases: the `kenya-smoke` cube is 52 MB and `dekads` takes 5.9 s; the `kenya` cube is 733 MB and `dekads` takes 83 s. The copy of minimum temperature (`tmin.zarr`) is 30 MB and 448 MB.

The download time depends on the connection. An Africa box has about 60 times the cells of the Kenya box.

## Checking a cube

```bash
uv run python scripts/heat_tier_check.py runs/kenya.yaml
```

For each crop this places the heat window in every year, applies the day rules proposed in [decision 0007](../decisions/0007-heat-windows.md), and prints the share of land cells in which each tier is reached nearly every year, nearly never, or in between. A threshold that is reached nearly every year across the area is a constant, not a hazard. The results for Kenya are in [the Kenya heat check](../explanation/kenya-heat-check.md).
