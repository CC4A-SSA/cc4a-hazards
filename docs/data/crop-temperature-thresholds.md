# Crop temperature thresholds

The heat hazard compares daily maximum temperature with what each crop tolerates. The limits come from one table of values by growth stage, transcribed from the report below: 84 rows, one per growth stage, for 16 crops.

**The table is not in this repository.** The report's terms allow personal and non-commercial copying only ([Reuse terms](#reuse-terms)), so the transcription is kept in each machine's data root, and the code reads it from there:

`$CC4A_HAZARDS_DATA/reference/crop_temperature_concern2017.csv`

or from the path in `CC4A_HAZARDS_CROP_TABLE`. The code accepts only the checked transcription, by its SHA-256:

`6c446c484a0ee2484efc7047c3d890db9513285ba954f5caf4b542c7d73573df`

A different file is refused, so a changed table needs a code change, and the stage keys change with it ([decision 0008](../decisions/0008-stage-outputs.md)). Without the table, the `calendar`, `seasons` and `perennials` stages and the `crops` and `heat-windows` commands stop with a message saying so, and the one test that reads it (`crop_table` marker) is skipped. Every other test reads a made-up stand-in, `tests/data/crop_table_standin.csv`: the same crops, MapSPAM codes and number of stages, with temperatures and durations from a formula, so no value of the report is in the repository.

To build the table, transcribe the report's temperature figures into the columns below, one row per stage, and check it with `scripts/verify_concern_table.py` ([How the table was checked](#how-the-table-was-checked)).

## Source

Concern Worldwide (2017). *Crop weather and climate vulnerability profiles*. Dublin: Concern Worldwide. 72 pages.
<https://admin.concern.net/sites/default/files/media/migrated/crop_weather_and_climate_vulnerability_profiles_.pdf>

The report draws one temperature figure per crop. Each figure shows, by growth stage:

- the **optimum day temperature** range (a blue box);
- the **optimum night temperature** range, for some stages (a hatched red box);
- a **maximum** and a **minimum**, which the report calls ceiling (lethal) temperatures;
- for some stages a night-time maximum or minimum, marked with a moon;
- how long the stage lasts, in days.

The report defines no severity classes. How its values become heat tiers is set by [decision 0006](../decisions/0006-heat-tiers.md). Which stages count for each crop is set by [decision 0007](../decisions/0007-heat-windows.md).

## What the table holds

Only what the figures show. A value a figure does not show is left blank. Nothing is carried over from a neighbouring stage, and nothing is computed.

| Column | Meaning |
|---|---|
| `crop` | Crop name |
| `mapspam_code` | MapSPAM 2020 crop code. Blank for Bambara groundnut, which MapSPAM does not map on its own |
| `stage_order`, `stage` | Position and name of the growth stage, as printed |
| `duration_group` | Stages with the same number share one duration in the figure |
| `duration_min_days`, `duration_max_days` | Shortest and longest duration. A blank maximum means the report gives no upper limit |
| `opt_day_low_c`, `opt_day_high_c` | Optimum day temperature range, °C |
| `opt_night_low_c`, `opt_night_high_c` | Optimum night temperature range, °C |
| `max_c`, `max_night_c` | Ceiling temperature by day, and at night, °C |
| `min_c`, `min_night_c` | Lowest tolerated temperature by day, and at night, °C |
| `basis` | `air`, or `soil` where the figure says the values are soil temperatures |
| `figure`, `page` | Where in the report the row comes from |
| `note` | Anything a reader needs to interpret the row |

Stage timing and heat thresholds are worked out in code from these columns, by `stage_windows`, `heat_window` and `window_thresholds` in the [Python API](../reference/api.md). They are not stored, so they cannot fall out of step with the source values.

## What each crop supports

```bash
uv run cc4a-hazards crops
```

It prints, per crop, the MapSPAM code, the number of stages, how many have an air-temperature ceiling and an air-temperature optimum, and the stage durations added up. The output is not reproduced here, because it repeats the table.

What the table supports, stage by stage:

- **56 of 84 stages have an air-temperature ceiling.** Of the other 28, 25 can have a moderate tier at most, unless a ceiling is taken from somewhere else. The last 3 are potato stages given as soil temperature, which can have no tier.
- **Cassava and sweet potato have no ceiling at any stage.** The report gives them optimum ranges only.
- **Potato is mostly soil temperature.** Three of its four stages cannot be compared with air temperature at all.
- **Four crops have no stage durations** (rice indica, pigeon pea, cassava, sweet potato), so their stages cannot be placed in the season from this table.
- **Sunflower's durations are single values**, so its cycle has no range.
- **Rice has two profiles.** `rice` is the general one. `rice_indica` is a second figure for the indica subspecies, taken from one study. Both carry the MapSPAM code `rice`; a run has to pick one.
- **Common bean durations are for dry beans.** The figure also gives shorter ones for green beans, kept in the note.
- **28 stages have night-time optimum ranges.** The heat tiers do not use them yet.

## From stages to one set of thresholds per crop

Heat is not judged stage by stage. Each crop has one **heat window** ([decision 0007](../decisions/0007-heat-windows.md)):

- crops grown for their seed (cereals, legumes, sunflower): the **reproductive** stages, from flowering to the end of grain, pod or seed filling;
- crops grown for a root or tuber: the **whole season**.

Within the window, the moderate tier starts at the lowest optimum upper end among the stages, and the extreme tier at the lowest ceiling among them. The severe tier starts halfway between, as a starting proposal.

```bash
uv run cc4a-hazards heat-windows
```

It prints each crop's window (first and last stage, when it starts and how long it lasts, in days after sowing) and its moderate, severe and extreme thresholds in °C. The resulting thresholds, which the pipeline uses, are listed in [decision 0007](../decisions/0007-heat-windows.md).

Not settled, and listed in the decision record: the rice values are too low to use as they are, potato rests on one stage, and three crops have a moderate tier only.

## How the table was checked

1. Each figure page was rendered as an image and read by eye, value by value.
2. The numbers were then compared by script with the text layer of the report. The script sorts each figure's labels into one column per stage and compares the numbers in every column with the table row, in both directions. It does the same for the durations.

```bash
uv run python scripts/verify_concern_table.py path/to/the_report.pdf
```

On 21 Nov 2026 it reported `0 problem(s)` for all 16 crops.

The script cannot tell a maximum from a night maximum, or a day box from a night box. Those roles are drawn, not written. They rest on the reading by eye alone.

Three things in the figures have no label and so are recorded as notes, not values:

- common bean, germination: a night band drawn at about 12 °C;
- sunflower, late vegetative: a minimum marker at about 7 °C;
- cowpea, leaf development and pod formation: night bands drawn wider than their single label.

The report's Figure 29 is captioned "Cassava water requirements" but shows temperature. It is used here as the cassava temperature figure.

## Differences from the earlier workbook

The earlier pipeline kept these values in `metadata/crop_climate_profiles.xlsx` in the `hazards_prototype` repository. No code read it. Compared cell by cell on the six columns both tables share, **66 of 504 cells differ, across 13 of the 16 crops**.

| Column | Kind of difference | Cells | Example |
|---|---|---|---|
| Optimum day range | Different value | 8 | Maize: the tasselling box (19 to 30 °C) was missing, and the stages after it had each other's values. Sorghum panicle formation and floral initiation likewise |
| Ceiling | Different value | 8 | Maize kernel development and ripening 38, figure 36. Rice indica grain filling 31.9, figure 31.3 |
| Ceiling | Filled in where the figure has none | 18 | Cassava's ceiling was set equal to the top of its optimum range, at all six stages |
| Minimum | Different value | 6 | Sorghum seedling growth 9, figure 0 |
| Minimum | Filled in where the figure has none | 7 | Sorghum, four stages |
| Minimum | Missing | 3 | Sunflower |
| Duration | Missing, misplaced or recorded differently | 16 | Cowpea establishment had leaf development's 25 to 30 days. Durations shared by two stages, and open-ended ones, are now recorded as such |

The workbook also held columns this table does not carry over:

- `start_*_dap` and `end_*_dap`: they repeated the durations in every row. Timing is now computed.
- `sensitivity_weight` and `rationale`: their origin is not recorded.

Its `water` sheet (crop water needs by zone) is not rebuilt. Drought is classified on season rainfall totals, and whether the report's water needs feed into that is not decided.

## Reuse terms

The report is © Concern Worldwide 2017. Its reuse statement covers personal and non-commercial copying with acknowledgement. Publishing the transcribed table in a public repository would go beyond that, so since 17 Dec 2026 it is kept out of the repository and its history (Pete: "Clean history"), and read from the data root. This page and the decision records describe the table and cite the report; the per-crop thresholds of [decision 0007](../decisions/0007-heat-windows.md) are the pipeline's own results, worked out from it. See the [licence register](licences.md).
