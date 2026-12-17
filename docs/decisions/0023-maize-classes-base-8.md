# 0023 Maize classes are counted above 8 °C; the step at 1,100 mm is kept and marked

**Status:** Accepted, 13 Dec 2026, built in `calendar` (version 5). Pete's words, typed in the CC4A orchestrator session: "Base 8 °C" (the base of the maize classes) and "Keep fixed, flag" (the step at 1,100 mm). It supersedes the base and the four values of the maize classes in [decision 0018](0018-maturity-classes.md), point 5, and settles item 3 of "Not decided" in 0018 and, for now, item 3 in [decision 0017](0017-first-calendar.md). The class values stay **Pending expert review**.

## Context

**The base.** Decision 0018 counts the maize classes in degree days between 10 and 30 °C. No source gives them on that base: every number was converted from CERES-Maize coefficients, which the model counts above 8 °C, or from day classes (research note [Maturity classes](../research/maturity-classes.md#1-maize), sections 1.2 and 1.3). On a base of 10 °C a variety needs about 10 % fewer degree days in the cool highlands than in the warm lowlands, so one class means a different variety at Kitale and at Kano. The research note found base-8 classes steadier across altitude: the highland late hybrid H614 (1,880 to 2,000 on base 8) equals the lowland late class.

**The step.** In the West African savanna between 600 and 1,100 mm a year, sorghum and pearl millet follow the photoperiod rule (decision 0017, point 3); above 1,100 mm they fall back to the Concern (2017) lengths, 110 and 114 days. The cycle jumps at the line: Sikasso 110 days, Bamako 146 and Ouagadougou 154. The long landraces of the wetter savanna are not covered, and no checked source yet says how long they grow there.

## Decision

1. **The maize classes are degree days between 8 and 30 °C** from sowing to physiological maturity:

    | Class | Degree days, base 8 | Was, base 10 (0018) | Base-8 values behind it (research note, computed) |
    |---|---|---|---|
    | Extra-early | 1,350 | 1,200 | Nigerian extra-early 1,350 to 1,440; Zimbabwe short 1,310; Katumani at Embu 1,200; Brico 1,580 |
    | Early | 1,600 | 1,400 | Nigerian early 1,560 to 1,650; Zimbabwe medium 1,610; H511 at Embu 1,520; 2014 TZE-Y 1,710 |
    | Intermediate | 1,750 | 1,550 | Nigerian intermediate 1,740 to 1,830 |
    | Late | 1,900 | 1,700 | Nigerian late 1,810 to 1,860; H614 1,880 to 2,000; Zimbabwe long 1,990 |

    Each base-8 value is the base-10 class of 0018 at the lowland temperature it was set for (26 °C, so 18 degree days on base 8 for every 16 on base 10), rounded to the nearest 50 within the range of the base-8 values. The upper limit stays 30 °C. Nothing else in 0018 changes: four classes, the longest that matures within 45 days after the usual end of the rains, the shortest flagged where none does.
2. **No new data are needed.** The dekadal cube of both runs already holds degree days above 8 °C (run setting `degree_day_bases_c`).
3. **Above 1,100 mm the fallback stays,** 110 days for sorghum and 114 for pearl millet, and the calendar marks those cells: `cycle_source` 8, `wet_savanna_fixed`, for photoperiod crops in West African cells with one rainy season and 1,100 mm or more. The step is a known limit. Extending the photoperiod rule above 1,100 mm needs literature on wet-savanna landraces first.

## What it gives

Maize, first season, all cells counted equally; calendars `0d3a086aef7a4444` (Kenya) and `2c885c3a5454d506` (Sahel) on base 10, `d41ad9658df76a77` and `7f4c0287460349b1` on base 8:

| Run | Base | Cells with a cycle | Extra-early | Early | Intermediate | Late | No class fits | Median cycle |
|---|---|---|---|---|---|---|---|---|
| Kenya | 10 | 33,101 | 20 % | 23 % | 10 % | 47 % | 2,921 | 99 days |
| Kenya | 8 | 33,161 | 24 % | 20 % | 8 % | 48 % | 2,377 | 99 days |
| Sahel | 10 | 146,268 | 0 % | 0 % | 1 % | 98 % | 0 | 96 days |
| Sahel | 8 | 146,268 | 0 % | 1 % | 1 % | 98 % | 0 | 96 days |

The cool highlands get shorter cycles, as intended: Kitale 179 to 166 days (late class), Eldoret 200 to 195, Nakuru 158 to 140, Machakos 142 to 127, Embu 106 to 101. The warm lowlands barely move: Kisumu 113 and 91 to 112 and 92, Kakamega 145 to 138. Embu, Machakos and Nakuru are still flagged in the first season. The crop-model check of 0018 (research note, section 1.4) ran H614 at Kitale for 176 days; the calendar now gives 166, where it gave 179.

In the Sahel run 45,363 cells carry `wet_savanna_fixed` for sorghum and for pearl millet: the cells that decision 0017 counted under the fallback.

## Why

- **The classes come from models with a base of 8 °C.** Counting them on that base drops one conversion, and the assumed temperatures that came with it, from all but the lowland cells.
- **One class means one variety everywhere.** On base 10 the highland late hybrids fell into the intermediate class only because the highlands are cool.
- **Marking the step costs nothing and hides nothing.** The fallback is a known weak point; a map can now show where it applies.

## Consequences

- **The calendar's stage version is 5,** and both runs have new calendars. Calendars of version 4 are superseded: work that reads them (stream B's tier tables, the crop-model runs) should move to the new keys.
- **Sowing and the heat window's share are unchanged;** the heat window moves with the cycle.

## Rerun

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards calendar runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards calendar runs/sahel.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/calendar_at_places.py runs/kenya.yaml maize
```

## References

- Adnan AA, Diels J, Jibrin JM, Kamara AY and others (2020), Gummadi S and others (2020), Mugiyo H and others (2021), and the DSSAT cultivar file: the sources of the base-8 values, listed with what was read in [decision 0018](0018-maturity-classes.md) and the research note.
- Concern Worldwide (2017) for the fallback lengths: see [crop temperature thresholds](../data/crop-temperature-thresholds.md).
