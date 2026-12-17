# 0017 The first season calendar: what it holds and the parameters it uses

**Status:** Proposed, built, 9 Dec 2026. Pete asked for the `calendar` stage. Decisions [0013](0013-cycle-length-annual-crops.md) and [0016](0016-window-position.md) say how a window is placed and how long it is; several of their inputs do not exist yet. This record says what the first calendar holds, which parameters it uses in their place, and what it leaves out. Every parameter is **Pending expert review**. Built so that it can be tested; built does not mean accepted. Since 10 Dec 2026 sowing is 15 days after the usual onset in one-season West Africa ([decision 0020](0020-sowing-delay.md)): the Sahel figures below are from before that, with sowing on the onset. The step at 1,100 mm is kept and flagged (Pete, 13 Dec 2026: "Keep fixed, flag").

## Context

Decision 0013 gives a method per crop group. Of its inputs, the pipeline has today:

- the usual onset and cessation of the rains, from the `onset` stage;
- climatological degree days and rainfall, from the dekadal cube ([decision 0015](0015-degree-days.md));
- the stage durations of Concern Worldwide (2017).

It does not have: thermal times per crop and maturity class; the country table of trial medians; the FAO Crop Calendar tool (held for its licence); GEOGLAM; RiceAtlas; season shares from statistics; the inputs of the perennial windows ([decision 0014](0014-perennial-windows-second-pass.md)).

## Decision

**1. The calendar has no year axis.** One usual onset and cessation per cell and season: the medians of the years' onsets (decision 0016). A season has usual dates where it began in at least 10 years.

**2. Maize follows thermal time: 1,500 degree days between 10 and 30 °C, one class everywhere.** The cycle is the number of days, from the usual onset, for the climatological degree days to reach that total. The total is the midpoint of the 1,400 to 1,600 degree days above 10 °C that the research note works out for every Kenyan maize class from Kassam et al. (1991). The 30 °C limit is the usual upper temperature for maize development, and the upper limit of the second measure of Lobell et al. (2011).

**3. Sorghum and pearl millet follow the photoperiod rule in the West African savanna,** as decision 0013 words it: flowering 10 days before the usual end of the rains and at least 60 days after sowing; maturity 32 days later (the middle of 30 to 35). The heat window there runs from flowering to maturity. In the Sahel they have a fixed length, 95 and 90 days (the middles of the ranges in decision 0013), cut short where it would run more than 15 days past the usual end of the rains. The rules apply in cells with one rainy season between 18° W and 25° E and 4° and 20° N: savanna where the mean yearly rainfall is 600 to 1,100 mm, Sahel under 600 mm.

**4. Every other crop falls back** to the Concern (2017) stage durations summed (the midpoint of the shortest and longest totals; the shortest where the report gives no upper limit), and to 120 days where the report gives none. This is the end of the order in decision 0013: the country route in front of it is not built.

**5. The heat window keeps its share of the season.** The start and length of the window of [decision 0007](0007-heat-windows.md), in Concern's days, are scaled by the cycle length over the Concern total.

**6. Season weights are a default:** 1 with one season, 0.5 each with two (decision 0004, point 3).

**7. Each length carries the rule that set it** (`cycle_source`), so a fallback can be told from a result (decision 0004, point 9).

**8. The parameters sit in one table** shipped with the package, `crop_cycle_methods.csv`. Annual crops of the Concern table are in the calendar; cassava and the other perennial crops are not.

## What it gives for Kenya

Maize, first season, 1982 to 2024, all land cells counted equally:

| Place | Mean temperature | Cycle | Rainy season (onset to cessation) |
|---|---|---|---|
| Eldoret | 18.1 °C | 194 days | 163 days |
| Nakuru | 18.0 °C | 194 days | 52 days |
| Machakos | 19.1 °C | 184 days | 49 days |
| Kitale | 19.7 °C | 158 days | 207 days |
| Embu | 21.3 °C | 137 days | 55 days |
| Kakamega | 21.9 °C | 127 days | 212 days |
| Kitui | 22.4 °C | 123 days | 45 days |
| Kisumu | 25.3 °C | 99 days | 76 days |
| Garissa | 28.9 °C | 84 days | 37 days |
| Kilifi | 29.3 °C | 82 days | 93 days |

- Over 32,990 cells the median cycle is 97 days, and 82 to 179 days from the 5th to the 95th percentile. Another 438 cells have a season and no cycle: 187 hold rainfall but no temperature, and in 251 the total is not reached within a year, which is too cold for maize.
- **The spread is the one the research note describes:** about 90 days in the warm lowlands and about 190 in the cool highlands. The highland hybrid H614 takes 191 days at Trans Nzoia (Kipkulei et al. 2022); the calendar gives 158 to 194 days at Kitale and Eldoret.
- **One class is too long where farmers grow early varieties.** At Machakos and Kitui the cycle is 184 and 123 days. Farmers in those dry areas grow early maize, which needs less thermal time. A class per place is the missing input (decision 0013, not decided 2).
- **In 54 % of cells the cycle is more than 30 days longer than the rainy season.** Part of that is the definition: the cessation is where the rains fall back below their yearly mean, and a crop goes on growing on soil water. Part is the single class.

Rerun:

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards calendar runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/calendar_at_places.py runs/kenya.yaml maize
```

## What it gives for the Sahel

The Sahel run (17.6° W to 24° E, 7.4° to 17° N), 146,913 cells with one rainy season, all counted equally:

| Rule | Cells | Sorghum cycle (5th to 95th percentile) | Pearl millet cycle |
|---|---|---|---|
| Photoperiod (600 to 1,100 mm) | 45,785 | 153 days (133 to 192) | 153 days (133 to 192) |
| Sahel, fixed (under 600 mm) | 55,765 | 95 days (79 to 95) | 90 days (79 to 90) |
| Fallback (1,100 mm and over) | 45,363 | 110 days | 114 days |

- **Under the photoperiod rule flowering falls on day 266, 24 September** (days 257 to 277 from the 5th to the 95th percentile). That is the narrow September window the research note reports for Malian landraces. At Bamako: sowing on day 151, flowering on day 265, a cycle of 146 days. The floor of 60 days to flowering is reached in no cell.
- **In the Sahel the end of the rains cuts the cycle short** in 20 % of cells for sorghum and 14 % for pearl millet.
- **There is a step at 1,100 mm.** At Sikasso (fallback) sorghum has 110 days; at Bamako and Ouagadougou (photoperiod) 146 and 154. The long landraces of the wetter savanna are not covered.
- **Maize by thermal time** runs 78 to 93 days across the box (median 83): the lowlands are warm everywhere. In 645 cells with rainfall and no temperature there is no cycle.

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards calendar runs/sahel.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/calendar_at_places.py runs/sahel.yaml sorghum \
    Bamako:12.65:-8.00 Sikasso:11.32:-5.67 Ouagadougou:12.37:-1.52 Niamey:13.51:2.11
```

## Why

- **A calendar that says what it does not know is usable now.** The `seasons` stage and the maize tests of the evidence work need a start and a length per cell. Waiting for every input would hold both up.
- **Thermal time uses what the cube already holds.** Degree days between two temperatures are a difference of two stored variables.
- **The climatological rate, not each year's.** Lengths are fixed per cell (decision 0013), so they come from the mean year.

## Consequences

- **Most crops have one length everywhere.** Their windows move with the onset but not with temperature.
- **Yam is wrong.** Its 85 days are a part of the cycle; trials give about 190.
- **The calendar is rebuilt when the dekadal cube is,** because it reads degree days from it. It takes seconds.
- **A change to the methods table needs the stage's version raised:** the table is not a run setting.

## Not decided

1. The thermal time and base for maize, and whether one class is acceptable until a class by place exists.
2. Thermal times for common bean, potato, wheat and highland sorghum.
3. The limits of the West African rules: the box and the rainfall bands, and what sorghum and pearl millet get above 1,100 mm. Settled for now 13 Dec 2026: "Keep fixed, flag". Above 1,100 mm sorghum keeps 110 days and pearl millet 114; the step is a known limit, and the calendar marks those cells with a `cycle_source` of their own (`wet_savanna_fixed`, [decision 0023](0023-maize-classes-base-8.md)). Extending the photoperiod rule needs literature on wet-savanna landraces first.
4. The country table of trial medians, and with it the licence questions of decision 0013.
5. Season weights from statistics (decision 0004, points 5 to 9).
6. Whether a cycle should be capped by the length of the rainy season.

## References

DOIs were checked on Crossref on 8 Dec 2026 by the research session; "Read" is what that session read.

- Kassam AH and others (1991). *Agro-ecological land resources assessment for agricultural development planning: a case study of Kenya*. World Soil Resources Report 71/4. FAO. No DOI. Read: Table A4.1. The 1,400 to 1,600 degree days are worked out from that table in the research note [Sowing dates and cycle length](../research/sowing-and-cycle-length.md#2-cycle-length-days-thermal-time-or-photoperiod); not read for this record.
- Kipkulei HK, Bellingrath-Kimura SD, Lana M, Ghazaryan G and others (2022). Assessment of maize yield response to agricultural management strategies using the DSSAT–CERES-Maize model in Trans Nzoia County in Kenya. *International Journal of Plant Production* 16: 557-577. <https://doi.org/10.1007/s42106-022-00220-5> Read: full text.
- Concern Worldwide (2017): see [decision 0006](0006-heat-tiers.md). Lobell et al. (2011): see [decision 0015](0015-degree-days.md). The photoperiod rule and its sources: see [decision 0013](0013-cycle-length-annual-crops.md).
