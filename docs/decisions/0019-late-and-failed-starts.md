# 0019 Late and failed season starts are flags; the onset method is tested before the usual onset is fixed

**Status:** Points 1 and 4 accepted, 10 Dec 2026, on Pete's rulings given in the CC4A evidence work and passed on by its orchestrator. Point 3 accepted 13 Dec 2026 with its 20 days (Pete: "20 days"); the value is **Pending expert review**. Point 2 is proposed and **Pending expert review**. The test of point 4 was run on 10 Dec 2026 and its result is below; the choice it informs is open. Built in the `seasons` stage, 13 Dec 2026 ([decision 0026](0026-seasons-stage.md)), as `start_flag`. It settles item 4 of [decision 0011](0011-season-starts.md) for now, and says how item 1 of "Not decided" in [decision 0016](0016-window-position.md) will be settled.

## Context

[Decision 0016](0016-window-position.md) places a season window at the cell's usual onset and keeps each year's onset for drought. Two things were left open.

**How a late onset and a season that did not begin enter the drought hazard.** The `onset` stage records both, per cell and year ([decision 0011](0011-season-starts.md)). The choices were to turn them into loss (a failed season as the worst tier, a late one as a shortened season), or to record them beside the tier and leave the loss alone.

**Which statistic stands for the usual onset, and whether the rainfall onset is the right source at all.** Pete asked whether the rainfall method is objectively better than JRC ASAP phenology, given its weaknesses: it finds one long season where two unequal rainy seasons run together, and its end of the rains falls early. Decision 0011 compared the two with each other in Kenya. Neither has been compared with dates on which crops were planted.

## Decision

1. **A late start and a failed season are recorded as flags beside the tier. They do not change the loss** (accepted; Pete: flag only for now).
2. **A failed season** is a season-year in which the `onset` stage found that the rains did not begin (its `NO_SEASON` flag).
3. **A late start** is a season-year whose onset falls more than 20 days after the cell's usual onset. Twenty days is the span within which most Kenyan farmers planted around a modelled start of season (Krell et al. 2022, abstract only), and the limit already used to describe the spread in decision 0016.
4. **The onset method is tested before the usual onset is fixed** (accepted; Pete agreed to test first). The rainfall onset and ASAP's start of season are each compared with planting dates of field trials in ERA and with published crop calendars, and the result is reported. Pete then chooses the source, and the median or the mean. Until then the median of the years' rainfall onsets stays.

## What the flags would mark

Season-years in the cells with an onset in at least 20 years, 1982 to 2024, all cells counted equally:

| Run | Season | Late start | Failed season |
|---|---|---|---|
| Kenya | First | 18 % | 7 % |
| Kenya | Second | 17 % | 21 % |
| Sahel | First | 10 % | 1 % |

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/onset_spread.py runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/onset_spread.py runs/sahel.yaml
```

## What the test found

Run on 10 Dec 2026 with `scripts/planting_dates_against_onset.py`. Planting dates are those of rain-fed cereal and legume trials in ERA (release 2026.1), given to within 7 days, one per site and date. A gap is planting less season start, in days; "size" is the median size of the gap.

| Run | Events (sites) | Season start | Median gap | Size | Within 30 days |
|---|---|---|---|---|---|
| Kenya | 99 (41) | Rainfall onset of that year | +17 | 20 | 61 % |
| | | Median of the years' onsets | +9 | 15 | 66 % |
| | | Mean of the years' onsets | +10 | 17 | 70 % |
| | | Start in the mean annual cycle | +16 | 27 | 53 % |
| | | ASAP start of season | −5 | 18 | 74 % |
| Sahel | 349 (135) | Rainfall onset of that year | +31 | 41 | 40 % |
| | | Median of the years' onsets | +37 | 47 | 32 % |
| | | Mean of the years' onsets | +37 | 46 | 32 % |
| | | Start in the mean annual cycle | +45 | 54 | 27 % |
| | | ASAP start of season | +16 | 40 | 44 % |

By the usual length of the cell's rainy season (median gap, share within 30 days):

| Run | Rainy season | Events | Median rainfall onset | ASAP |
|---|---|---|---|---|
| Kenya | Under 90 days | 71 | +1, 76 % | −4, 76 % |
| Kenya | 150 to 210 days | 15 | +16, 60 % | −11, 73 % |
| Sahel | 90 to 150 days | 211 | +25, 44 % | −1, 58 % |
| Sahel | 150 to 210 days | 129 | +58, 12 % | +57, 21 % |

- **In Kenya the two sources are about as good as each other.** Trials were sown about 9 days after the usual rainfall onset and about 5 days before ASAP's greening. Each is the nearer one for about half the events.
- **In the Sahel run the rainfall onset is early.** Trials were sown about five weeks after it. ASAP is nearer where the rains last 90 to 150 days, and no better where they last longer.
- **Where the rains last more than 150 days neither source gives the sowing date:** trials were sown about two months into the rains. Maize in the Sahel run was sown 54 days after the usual onset. In a long rainy season the start of the rains is not when a crop is sown.
- **The usual onset is nearer than the onset of that year** in Kenya, which supports the fixed window of decision 0016. In the Sahel run the year's onset is a little nearer.
- **The median and the mean of the years' onsets give nearly the same result.** The start in the mean annual cycle is the furthest in both runs.
- **Published calendars agree in direction** ([research note](../research/sowing-and-cycle-length.md#data-check-calendar-planting-against-the-pipelines-onset)): GGCMI phase 3 plants sorghum 16 days and millet 21 days after the usual onset in the Sahel run, and maize on the onset in Kenya.

What it does not show: trial dates are not farmers' dates, 41 sites stand for Kenya, and ASAP is one average calendar for 2003 to 2016 with no value per year.

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run --with pyarrow --with pandas --with rasterio \
    --with matplotlib python scripts/planting_dates_against_onset.py \
    runs/kenya.yaml ERA_COMPILED.parquet ASAP_DIR
```

`ERA_COMPILED.parquet` is `era_compiled.parquet` of ERA release 2026.1 (CC BY 4.0: the terms of use of the published ERA record, doi:10.7910/DVN/C3YBNN, read 16 Dec 2026; see the [licence register](../data/licences.md)). The figures above are aggregates of ERA planting dates, published with attribution (Pete, 16 Dec 2026: "Public, attribute"); `ASAP_DIR` as in decision 0011. Repeat with `runs/sahel.yaml`.

## Why

- **A flag loses nothing.** The dry weeks before a late onset already fall inside the fixed window and count towards drought (decision 0016). A flag adds the reason without counting it twice.
- **No loss function exists for a late or failed start.** The evidence work has loss functions for heat and drought within a season. Turning a failed season into the worst tier would be a rule without a source.
- **A source should be tested against what it stands for.** The usual onset stands for when crops are sown. Planting dates of trials are the nearest record of that the project holds.

## Consequences

- **The `seasons` stage carries two flags per cell, season and year,** beside what it sums.
- **A failed season still has a window,** at the usual dates (decision 0016), and its heat and drought are summed as in any year.
- **About one season-year in four carries a flag in Kenya's first season,** and more than one in three in its second.
- **Trial planting dates are not farmers' dates.** Trials are often sown on a fixed plan or with irrigation at establishment. The test reads them as a check, not as the truth.

## Not decided

1. The limit for a late start: 20 days, another number, or a share of the cell's own spread. Settled 13 Dec 2026: "20 days", Pending expert review.
2. Whether the flags should later enter the loss, and how.
3. The source and the statistic of the usual onset: after the test of point 4.

## References

The DOI was checked on Crossref on 8 Dec 2026 by the research session behind decision 0016.

- Krell N, Davenport F, Harrison L, Turner W and others (2022). Using real-time mobile phone data to characterize the relationships between small-scale farmers' planting dates and socio-environmental factors. *Climate Risk Management* 35: 100396. <https://doi.org/10.1016/j.crm.2022.100396> Read: abstract only.
- Dunning et al. (2016) and the ASAP phenology: see [decision 0011](0011-season-starts.md).
