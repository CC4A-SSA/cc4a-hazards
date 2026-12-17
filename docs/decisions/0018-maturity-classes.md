# 0018 Maturity classes fitted to the rainy season

**Status:** Accepted, 10 Dec 2026, built in `calendar`. Pete agreed that crops need sensible variety classes per zone and chose to fit them to the rainy season; on 10 Dec he chose the end of the rains plus a fixed 45 days as the end a variety must finish by, as a working default. The maize classes (point 5) and the 45 days are **Pending expert review**. A water balance is the proper fix for the end of the season, to be scoped later. The base of the classes is superseded by [decision 0023](0023-maize-classes-base-8.md): 8 °C, not 10 °C.

## Context

Decision 0017 gave maize one maturity class everywhere, 1,500 degree days between 10 and 30 °C. It is too long where farmers grow early varieties: 184 days at Machakos, 123 at Kitui. No survey maps which class is grown where ([research note](../research/sowing-and-cycle-length.md#2-cycle-length-days-thermal-time-or-photoperiod)).

Farmers and breeders match a variety's duration to the length of the season. The pipeline has the usual onset and end of the rains in every cell, so it can do the same without new data.

## Decision

1. **A crop has three or four maturity classes,** each a thermal time from sowing to maturity (accepted).
2. **A cell gets the longest class that matures within 45 days after the usual end of the rains** (accepted; Pete chose the 45 days as a working default). The 45 days stand for growth on water stored in the soil. They are a judgement between the 20 days of FAO (1996) and the about 60 days by which ASAP's green season outlasts the pipeline's end of the rains (below). Where no class matures in time, the cell gets the shortest class, and the calendar flags it (`cycle_source` 7, `thermal_time_past_rains`).
3. **The classes sit in the methods table** beside the crop's base and upper temperature, from the shortest to the longest. The calendar stores the class of each cell and season (`cycle_class`).
4. **The cycle is counted from sowing,** which is the usual onset, or 15 days after it in one-season West Africa ([decision 0020](0020-sowing-delay.md)).
5. **Maize: four classes** (in the calendar, values pending expert review), in degree days between 10 and 30 °C from sowing to physiological maturity:

| Class | Degree days | Days at a mean of 26, 22 and 18 °C | What it rests on |
|---|---|---|---|
| Extra-early | 1,200 | 75, 100, 150 | Katumani (Embu) 1,000 to 1,150; Nigerian extra-early varieties 1,200 to 1,280; the IITA definition of 80 to 85 days gives 1,280 to 1,360 |
| Early | 1,400 | 88, 117, 175 | Nigerian early varieties 1,390 to 1,470; the IITA definition of 90 to 95 days gives 1,440 to 1,520; H511 and H513 at Embu 1,270 and 1,310 |
| Intermediate | 1,550 | 97, 129, 194 | Nigerian intermediate varieties 1,550 to 1,620; the highland hybrid H614 1,510 to 1,600; Kassam et al. (1991) 1,400 to 1,600 |
| Late | 1,700 | 106, 142, 213 | Nigerian late varieties 1,610 to 1,660; the long-season class of Zimbabwe 1,700 |

**No source gives these classes in degree days above 10 °C.** Breeders define classes in days; modellers give coefficients of the CERES-Maize model on a base of 8 °C. Every number in the table was worked out from those in the research note [Maturity classes](../research/maturity-classes.md#1-maize), with a season temperature assumed for each site. Each class is good to about 100 to 150 degree days, so neighbouring classes overlap. The late class is the least certain. The highland late hybrids fall in the intermediate class: they take long because the highlands are cool.

6. **Sorghum and pearl millet outside the photoperiod rule, and common bean, have no classes yet.** The note found days for a few improved varieties (pearl millet 72 to 82 and 105 to 112 days; sorghum 102 to 118 days at Hombolo, Tanzania) and no thermal times for a whole cycle.

## The end of the rains falls early

The rule leans on the end of the season, and the pipeline's is not the end of the growing period. The cessation of the `onset` stage is the day rainfall falls back below its yearly mean rate (Dunning et al. 2016). A crop goes on growing after it.

**How early,** measured against the end of season in JRC ASAP phenology (when greenness has fallen back), in cells with at least 10 % cropland, first season:

| Run | Cells | Usual length of the rains | ASAP length of season | ASAP end less the cessation |
|---|---|---|---|---|
| Kenya | 6,527 | 128 days (middle half 65 to 158) | 199 days | 65 days (56 to 79) |
| Sahel | 56,972 | 130 days (113 to 149) | 167 days | 60 days (52 to 68) |

At Embu the usual rains last 54 days and ASAP's season ends 62 days after them; at Machakos 42 and 76; at Eldoret 154 and 105; at Bamako 127 and 49. In both runs ASAP's season ends more than 30 days after the cessation in over 90 % of cells.

ASAP's end is later than a crop's maturity: a field stays green for some weeks after the grain is filled. So the allowance should be under 60 days. By how much is not measured.

**What the literature gives.** The growing period of FAO's agro-ecological zones ends when up to 100 mm of water stored in the soil has been used after the rains. The one number of days read in a source is 20 (FAO 1996, a worked example for Nazreth, Ethiopia). A table in the same guidelines gives 7 to 69 days for maize in Botswana by soil, from a full profile, so as upper values. 100 mm used at 3 to 5 mm a day lasts 20 to 33 days (worked out, not from a source). The FAO end of the rains is where rainfall falls below half of potential evapotranspiration; where it is wet, the pipeline's cessation falls earlier than that, so 20 days on top of it is too few there (the research note's reasoning, not tested).

**What the allowance does.** The rule run with the four maize classes above, Kenya:

| Days allowed after the cessation | First season: no class fits | Extra-early | Late | Eldoret | Second season: no class fits |
|---|---|---|---|---|---|
| 15 | 50 % of cells | 62 % | 32 % | extra-early, 156 days | |
| 20 | 46 % | 57 % | 33 % | early, 182 days | 73 % |
| 30 | 26 % | 49 % | 35 % | early, 182 days | |
| 45 | 9 % | 20 % | 47 % | intermediate, 200 days | 17 % |
| 60 | 5 % | 10 % | 69 % | late, 218 days | |

- **The allowance decides the result more than the classes do.**
- **With the 20 days of the literature, no class fits in almost half of Kenya's cells in the first season and three quarters in the second,** and they all get the extra-early class.
- **Eldoret needs 45 days to get the class its farmers grow:** late highland hybrids of about 190 days (H614: 191 days at Trans Nzoia, Kipkulei et al. 2022).
- **At Embu and Machakos no class fits even with 45 days.** Their usual rains last 54 and 42 days. Farmers there grow maize of four to five months (Gummadi et al. 2020, for Embu).
- **In the Sahel run the rule gives the late class to 87 % of cells with 20 days,** and the cycle is 91 to 98 days at Niamey, Tamale and Bamako: the lowlands are warm and the single rainy season is long enough.

**Options that were put to Pete** (he chose 1, with 45 days):

1. **The cessation plus a fixed allowance.** Simple. The literature says 20 days after an end of the rains that falls later than the pipeline's; the ASAP comparison says the green season ends about 60 days after the pipeline's cessation. A number between, 45 days, gives Eldoret its class and leaves 9 % of Kenya's cells without a fit.
2. **ASAP's end of season, less a few weeks for the green period after maturity.** Varies by cell as the growing period does. One average calendar for 2003 to 2016, and unreliable where ASAP misses a season (Kisumu).
3. **A water balance in the pipeline:** the growing period ends when rain and stored soil water no longer cover demand, as in FAO's length of growing period and in the soil water balance used for central Kenya by Oduor et al. (2020). Demand can be estimated from the minimum and maximum temperature the cube already holds. The most defensible, and the most work: a new stage.

## What it gives

Maize, first season, calendars of 10 Dec 2026, all cells counted equally:

| Run | Cells with a cycle | Extra-early | Early | Intermediate | Late | No class fits | Median cycle |
|---|---|---|---|---|---|---|---|
| Kenya | 33,101 | 20 % | 23 % | 10 % | 47 % | 2,921 (9 %) | 99 days |
| Sahel | 146,268 | 0 % | 0 % | 1 % | 98 % | 0 | 96 days |

At Kitale the late class, 179 days; Eldoret intermediate, 200 days; Kakamega late, 145 days; Kisumu late in the first season (113 days) and early in the second (91). At Embu, Machakos and Nakuru no class matures in time in the first season: they get the extra-early class, 106, 142 and 158 days, and are flagged. In the Sahel run the late class fits almost everywhere, 91 to 98 days at Niamey, Kano, Tamale and Bamako.

**The Sahel's fixed sorghum and millet are not changed.** Decision 0013 caps them at the end of the rains plus 15 days. With sowing 15 days after the onset ([decision 0020](0020-sowing-delay.md)) that cap cuts sorghum short in 59 % of the Sahel cells and pearl millet in 43 %. With 45 days, as here, it would be 5 % and 3 %:

| Days allowed | Sorghum (95 days): cut short, median | Pearl millet (90 days): cut short, median |
|---|---|---|
| 15 (decision 0013, built) | 59 %, 92 days | 43 %, 90 days |
| 30 | 20 %, 95 days | 14 %, 90 days |
| 45 | 5 %, 95 days | 3 %, 90 days |

Pete chose on 11 Dec 2026 to align the Sahel cap with the 45 days: [decision 0021](0021-sahel-cap-45-days.md).

## Why

- **It uses what the pipeline holds.** No map of varieties exists; the length of the season does.
- **It follows practice.** Breeding programmes release early varieties for short seasons and late ones for long seasons.
- **It says when it fails.** A cell where no class fits is marked, not hidden.

## Consequences

- **A crop's cycle changes in steps** across a map, at the lines where a longer class starts to fit.
- **The heat window keeps its share of the cycle** (decision 0017, point 5), so it moves with the class.
- **A change of classes or of the allowance needs the stage's version raised.**

## Not decided

1. A water balance to replace the 45 days: the growing period ends when rain and stored soil water no longer cover demand, as in FAO's length of growing period. To be scoped.
2. Settled: the cap of the Sahel's fixed lengths follows the 45 days ([decision 0021](0021-sahel-cap-45-days.md)).
3. Whether the maize classes should be counted from a base of 8 °C, as the models behind them are. On a base of 10 °C a variety needs about 10 % fewer degree days in the cool highlands than in the warm lowlands (research note). Settled 13 Dec 2026: "Base 8 °C" ([decision 0023](0023-maize-classes-base-8.md)).
4. Classes for sorghum and pearl millet outside the photoperiod rule, and for common bean. Ruled 13 Dec 2026: "Keep fixed, search". The single lengths stay; the APSIM cultivar files and ICRISAT class definitions are searched (results in [APSIM cultivar files and ICRISAT classes](../research/apsim-icrisat-classes.md): day classes for sorghum and pearl millet in eastern and southern Africa, none for common bean, no African thermal classes).
5. Whether the second season should take a shorter class than the rule gives, as farmers often do.

## Rerun

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run --with rasterio --with matplotlib python \
    scripts/end_of_rains_against_asap.py runs/kenya.yaml ASAP_DIR \
    Embu:-0.53:37.45 Machakos:-1.52:37.26 Eldoret:0.52:35.27
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/calendar_at_places.py runs/kenya.yaml maize
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/sahel_fixed_allowance.py runs/sahel.yaml 15 30 45
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/try_maturity_classes.py runs/kenya.yaml \
    maize "1200;1400;1550;1700" 15,20,30,45,60 Eldoret:0.52:35.27 Embu:-0.53:37.45
```

`ASAP_DIR` as in decision 0011, with `phenoe1_v05.tif`. The second command builds trial calendars in a temporary folder and leaves the run's calendar alone. Repeat either with `runs/sahel.yaml`.

## References

The research note [Maturity classes](../research/maturity-classes.md) holds the full list, with what was read of each. Its DOIs were checked on Crossref on 10 Dec 2026 by the research session; the four marked * were checked again for this record.

- Adnan AA, Diels J, Jibrin JM, Kamara AY and others (2020). CERES-Maize model for simulating genotype-by-environment interaction of maize and its stability in the dry and wet savannas of Nigeria. *Field Crops Research* 253: 107826. <https://doi.org/10.1016/j.fcr.2020.107826> * Read by the research session: methods, Tables 2 and 3. The source of the Nigerian classes.
- Badu-Apraku B, Talabi AO, Ifie BE, Chabi YC and others (2018). Gains in grain yield of extra-early maize during three breeding periods under drought and rainfed conditions. *Crop Science* 58: 2399-2412. <https://doi.org/10.2135/cropsci2018.03.0168> * Read by the research session: introduction, methods, Table 2. The IITA definitions in days.
- FAO (1996). *Agro-ecological zoning: guidelines*. FAO Soils Bulletin 73. Rome. <https://www.fao.org/4/W2962e/w2962e00.htm> No DOI. Read by the research session: chapter 2, Figure 2, Table 3 and the paragraph on Table 8.
- Gummadi S, Kadiyala MDM, Rao KPC, Athanasiadis I and others (2020). Simulating adaptation strategies to offset potential impacts of climate variability and change on maize yields in Embu County, Kenya. *PLOS ONE* 15: e0241147. <https://doi.org/10.1371/journal.pone.0241147> * Read by the research session: methods, Tables 3 and 4.
- Mugiyo H, Mhizha T, Chimonyo VGP, Mabhaudhi T (2021). Investigation of the optimum planting dates for maize varieties using a hybrid approach: a case of Hwedza, Zimbabwe. *Heliyon* 7: e06109. <https://doi.org/10.1016/j.heliyon.2021.e06109> * Read by the research session: methods, Table 2.
- Oduor NO, Ngetich FK, Kiboi MN, Muriuki A and others (2020). Suitability of different data sources in rainfall pattern characterization in the tropical central highlands of Kenya. *Heliyon* 6: e05375. <https://doi.org/10.1016/j.heliyon.2020.e05375> Read by the research session: methods. Cited for the method only.
- Kassam et al. (1991) and Kipkulei et al. (2022): see [decision 0017](0017-first-calendar.md).
- Dunning et al. (2016) and the ASAP phenology: see [decision 0011](0011-season-starts.md).
