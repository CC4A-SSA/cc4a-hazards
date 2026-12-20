# The season calendar

`calendar.zarr` is what the `calendar` stage builds. For each cell it says when the rains usually start and end, and for each crop how long the cycle is and where the heat window falls inside it. It has no year axis: a window has the same dates every year in a cell ([decision 0016](../decisions/0016-window-position.md)). What it holds today, and what is still missing, is in [decision 0017](../decisions/0017-first-calendar.md).

!!! warning "A first calendar"
    Only maize has a cycle length that follows temperature, in four maturity classes fitted to the rainy season. Most other crops fall back to one length everywhere, from the stage durations of Concern Worldwide (2017). Read `cycle_source` before using a length. Every parameter is pending expert review.

## Dimensions

| Dimension | Meaning |
|---|---|
| `lat`, `lon` | Cell centres in degrees, WGS 84. Rows run from north to south |
| `season` | 1 and 2. Season 2 is the one that starts between 31 May and 27 October ([decision 0011](../decisions/0011-season-starts.md)) |
| `crop` | A whole number per crop. The names are in the attribute `flag_meanings` of `crop`, in order |

## Variables

| Variable | Dimensions | Meaning | No data |
|---|---|---|---|
| `seasons` | cell | Rainy seasons a year with a usual onset: 0, 1 or 2 | never |
| `onset` | season, cell | Usual onset of the rains, days after 1 January: the median of the years' onsets | where the season began in fewer than 10 years |
| `cessation` | season, cell | Usual cessation, days after 1 January. Above 364 where the season ends in the next year | as `onset` |
| `sowing` | season, cell | Usual day of sowing, days after 1 January: the usual onset, plus 15 days in West African cells with one rainy season ([decision 0020](../decisions/0020-sowing-delay.md)). Windows start here | as `onset` |
| `years_with_onset` | season, cell | Years in which the season began | never |
| `years_failed` | season, cell | Years in which the rains did not begin | never |
| `weight` | season, cell | Weight of the season in the year's result. 1 with one season, 0.5 each with two. A default: shares from statistics are not built | never: 0 where no season |
| `cycle_days` | crop, season, cell | Days from sowing to maturity | where there is no season, no temperature data, or the cell is too cold for the crop |
| `cycle_source` | crop, season, cell | The rule that set the length, see below | never: 0 for none |
| `cycle_class` | crop, season, cell | The maturity class the length is of, counted from the shortest; the names are in the attribute `classes` ([decision 0018](../decisions/0018-maturity-classes.md)) | never: 0 where the crop has no classes or no cycle |
| `heat_start` | crop, season, cell | Days from sowing to the start of the heat window of [decision 0007](../decisions/0007-heat-windows.md) | as `cycle_days` |
| `heat_days` | crop, season, cell | Length of the heat window | as `cycle_days` |

## The rules behind `cycle_source`

| Code | Name | Rule | Crops today |
|---|---|---|---|
| 0 | `none` | No season, no temperature data, or the degree days are not reached within a year | |
| 1 | `thermal_time` | Days, from sowing, for the climatological degree days between the crop's base and upper temperature to reach its thermal time; with classes, the longest class that matures within 45 days after the usual end of the rains | maize: four classes of 1,200, 1,400, 1,550 and 1,700 degree days between 10 and 30 °C ([decision 0018](../decisions/0018-maturity-classes.md)) |
| 2 | `photoperiod` | Flowering 10 days before the usual end of the rains, and at least 60 days after sowing; maturity 32 days later | sorghum and pearl millet in West Africa, one rainy season, 600 to 1,100 mm a year |
| 3 | `sahel_fixed` | A fixed length, cut short where it would run more than 45 days past the usual end of the rains ([decision 0021](../decisions/0021-sahel-cap-45-days.md)) | sorghum 95 days and pearl millet 90 days in West Africa under 600 mm a year |
| 4 | `concern_sum` | The stage durations of Concern Worldwide (2017) summed: the midpoint of the shortest and longest totals | every crop without a rule above |
| 5 | `concern_min` | The same, where the report gives no upper limit: the shortest total | cowpea (70 days), yam (85 days) |
| 6 | `cycle_default` | 120 days, where the report gives no durations | pigeon pea, sweet potato |
| 7 | `thermal_time_past_rains` | As 1, for a crop with maturity classes: the shortest class, where even that one matures more than 45 days after the usual end of the rains, or the end is unknown. A flag: the cycle is longer than the season allows | maize: 9 % of Kenya's cells in the first season |
| 8 | `wet_savanna_fixed` | The Concern length kept, and marked, for sorghum and pearl millet in one-season West Africa above 1,100 mm a year ([decision 0023](../decisions/0023-maize-classes-base-8.md)) | sorghum, pearl millet |
| 9 | `trial_zone` | The median planting-to-harvest days of ERA and CAROB trials in the cell's CC4A warmth band (growing degree days above 0 °C a year, 1991–2020, as a mean daily temperature: below 15, 15–20, 20–25, 25 °C or more; Köppen–Geiger zones in calendar version 6), where at least 10 season-sites from at least 3 datasets lie in it, less the crop's harvest gap ([decision 0028](../decisions/0028-cycle-length-zones.md)) | cowpea, groundnut, soybean, rice, where the run sets `cycle_zones` |
| 10 | `trial_africa` | The same median over all of sub-Saharan Africa, where the cell's zone has too few trials | as 9 |
| 11 | `riceatlas` | The RiceAtlas season (Laborte et al. 2017) of the unit holding the cell's centre whose planting peak (the day the crop goes into the field, transplanting for transplanted rice) is nearest the cell's sowing, within 45 days: its `MATURITY`, which is time in the field, less a 7-day harvest gap ([decision 0033](../decisions/0033-rice-cycle-length-from-riceatlas.md), calendar version 9). Elsewhere rice keeps rule 9 or 10, also less 7 days | rice, where the run sets `rice_calendar` |

The parameters are in `src/cc4a_hazards/data/crop_cycle_methods.csv`. A change to that table needs the stage's version raised.

- **The heat window keeps its share of the season.** Its start and length in the Concern stage durations are scaled by the cycle length over the Concern total. Under the photoperiod rule it runs from flowering to maturity.
- **Yam is known to be wrong.** The 85 days are a part of its cycle; trials give about 190. It waits for the country table of trial medians.
- **A cycle can be longer than the rainy season.** The cessation is where the rains fall back below their yearly mean, and a crop goes on growing on water in the soil.

RiceAtlas (rule 11): Laborte et al. (2017), *Scientific Data* 4: 170074, doi:10.1038/sdata.2017.74; data doi:10.7910/DVN/JE6R2R, CC0. The run setting `rice_calendar` names the file `scripts/riceatlas_units.py` writes from the shapefile, kept under `inputs/` in the data root, and its SHA-256.

ERA values in the trial medians (rule 9): Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](licences.md). CAROB datasets keep their own licences, listed there too.

## Using it

```python
import xarray as xr

cal = xr.open_zarr("calendar.zarr")
crops = cal.crop.attrs["flag_meanings"].split()
maize = cal.isel(crop=crops.index("maize"), season=0)
sowing = maize.sowing  # days after 1 January
maturity = maize.sowing + maize.cycle_days
heat_from = maize.sowing + maize.heat_start
heat_to = heat_from + maize.heat_days
by_thermal_time = maize.cycle_source == 1
```

A window of Lobell et al. (2011) runs from `sowing` to `sowing + 150` ([decision 0015](../decisions/0015-degree-days.md)).

## Checking a calendar

```bash
uv run python scripts/calendar_at_places.py runs/kenya.yaml maize
```

This prints the calendar at ten places in Kenya (or at places you name as `NAME:LAT:LON`), the spread of the cycle length over all cells, the cells without a cycle, the length by rule, and the share of cells in which the cycle runs more than 30 days past the usual end of the rains.

## Not built

Trial medians for the fixed-days crops other than cowpea, groundnut, soybean and rice, the FAO Crop Calendar tool (held until its licence is settled), GEOGLAM, the second and third RiceAtlas seasons where the pipeline finds fewer rainy seasons, thermal times for common bean, potato, wheat and highland sorghum, maturity classes by place, second-season weights from statistics, and the windows of perennial crops ([decision 0014](../decisions/0014-perennial-windows-second-pass.md)).
