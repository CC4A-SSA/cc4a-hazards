# 0026 The `seasons` stage: each crop's hazard metrics by season and year, with their flags

**Status:** Accepted, 13 Dec 2026. Pete's words, typed in the CC4A orchestrator session: "Build it", for the stage that sums each crop's hazard over its window for every year, carrying the flags of decisions [0019](0019-late-and-failed-starts.md), [0022](0022-range-of-validity-flag.md) and [0025](0025-minimum-near-water-flag.md). This record was written before the stage was built. Built as `seasons`. The choices below that no ruling covers are **Pending expert review**. Since 14 Dec 2026 the snapshot (cc4a-evidence commit `cf6840fe067c57c96c3b4ac686118c1e47172963`, columns approved by Pete: "Add them") gives the windows of point 3: sorghum and pigeon pea heat 0.5 to 0.9 of the cycle, groundnut and pearl millet heat 0 to 1; the stage's version is 2. Since 15 Dec 2026 (version 3) the snapshot is cc4a-evidence commit `4afedcb917d90329018113d2c908e8180eaf7dda`, and groundnut heat's two-slope form (`exp_dd_two_slope`, the same metric) is computed like `exp_dd`.

## Context

The `calendar` stage gives each cell, crop and season a window with the same dates every year ([decision 0016](0016-window-position.md)): sowing, the cycle, the heat window inside it. The `dekads` stage holds rainfall and degree days in ten-day steps, which add up over any window ([decision 0002](0002-dekadal-cube.md)). The `onset` stage holds each year's onset. The CC4A evidence tables say which metric each loss function reads: for drought, season rainfall against the crop's requirement; for heat, degree days above a base (`metric_base_c`), summed over a window that differs by row: the calendar's heat window for maize and rice, 0.5 to 0.9 of the cycle for sorghum and pigeon pea (Pete, 13 Dec 2026: "A: loss window"), the whole season for groundnut.

## Decision

1. **The stage writes, for every crop of the calendar, season and year** (dimensions crop, season, year, lat, lon):
    - `drought_rain`: rainfall summed over the drought window, in mm;
    - `heat_degree_days`: degree days above the heat row's `metric_base_c`, summed over the heat window;
    - `heat_beyond_valid_range`: the flag of decision 0022 for `heat_degree_days`, judged on the cell's maturity class.
    The drought metric is a fraction of the crop's requirement, which the pipeline does not hold yet, so the drought range is not judged here.
2. **Which loss row:** the crop's own row in the snapshot of the evidence table (`loss_validity.csv`), where its form is computed (`ky_shortfall` for drought, `exp_dd` for heat). A crop whose row has another form (deferred, none), or has no row, gets no value for that hazard. The stage does not fall back to the `general` rows: which crops they cover is a rule of the evidence tables, not of the pipeline.
3. **Which window:** the row's `window_start_frac` and `window_end_frac`, as fractions of the calendar's cycle, where the evidence table gives them. Where it does not: the calendar's heat window for heat, the whole cycle for drought. (Stream B has been asked for the two columns; until they are in the snapshot, sorghum, pigeon pea and groundnut heat use the calendar's heat window, not their own.)
4. **Whole dekads:** a dekad is in a window when its midpoint falls between the window's first day and its end. Windows that cross 31 December run on into the next year's dekads. A window with a dekad without data, or running past the end of the cube, has no value.
5. **The season year** is the year of sowing. The years are the onset stage's years.
6. **Start flags**, by season, year and cell (`start_flag`, decision 0019): 0 on time; 1 late, an onset more than 20 days after the cell's usual onset (Pete, 13 Dec 2026: "20 days"); 2 failed, no onset that year; 255 where the cell has no usual season. They are counted from the usual onset, not from sowing (decision 0020, point 4). The metrics of a late or failed season are computed on the usual window all the same: the flags do not change the loss (decision 0019, point 1).
7. **The minimum-near-water flag**, per cell (`tmin_near_water`, decision 0025).
8. **The snapshot's commit and the methods table's checksum** go into the stage report. A new snapshot or a changed method raises the stage's version.

## Why

- **One sum per window and year** is what the loss functions read; everything else (requirement, loss, tiers, probability) is arithmetic on these sums in the next stage.
- **Reading the row, not choosing it,** keeps the pipeline and the evidence tables from disagreeing about which crop gets which function.
- **The usual window every year** follows decision 0016; the year's own onset is used only for the flags.

## Consequences

- **The `probability` stage can start:** requirement, loss and tiers on these sums, with the three flags lowering confidence.
- **Bambara groundnut has no metrics,** having no loss rows; legumes and roots with deferred heat rows have drought only.
- **The store is large** (crops × 2 seasons × years × cells); it is written in bands of rows like the calendar.

## Rerun

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards seasons runs/kenya.yaml
```

## References

- Decisions 0002, 0016, 0019, 0020, 0022 and 0025, and the CC4A evidence tables at the snapshot's commit ([loss-function ranges](../data/loss-function-ranges.md)).
- Krell N, Davenport F, Harrison L, Turner W and others (2022): the source of the 20 days, listed in [decision 0019](0019-late-and-failed-starts.md).
