# Kenya heat check

A first look at whether the crop heat thresholds work on real data. It is a check of the method, not a result. Nothing here should be quoted as the heat hazard of a crop.

First run on 23 Nov 2026 on the Kenya cube, 1981 to 2025, with temperatures as the source has them. Run again on 25 Nov 2026 on the cube with corrected temperatures ([decision 0010](../decisions/0010-correcting-the-temperature-level.md)), with the day rules of decision 0007 and with 20 other day rules:

```bash
uv run python scripts/heat_tier_check.py runs/kenya.yaml
for share in 0.25 0.5 0.75 0.9; do for days in 1 3 5 10 15; do
  uv run python scripts/heat_tier_check.py runs/kenya.yaml \
      --moderate-share $share --acute-days $days --biases 0
done; done
uv run python scripts/heat_tier_check.py runs/kenya.yaml \
    --crop-area SPAM_DIR/spam2020V1r2_SSA_PhysArea/spam2020V1r2_SSA_A_TA.csv
```

`SPAM_DIR` is a copy of MapSPAM 2020, version 1 release 2, sub-Saharan Africa (the Adaptation Atlas release, <https://doi.org/10.7910/DVN/Z0HK7R>, CC BY 4.0 in the [licence register](../data/licences.md)); the physical area of each crop, all technologies, at five arc-minutes. It is not kept in the repository. That the local copy is that release is read from its file names; the record was not opened.

## In short

Over all land, correcting the temperature moves where the tiers are reached but does not make them separate years, and neither does any of the day rules tried: a tier is reached in some years and not others in about an eighth of the land, and never in more than a third. **Counted over the land where each crop is grown, it is different**: the moderate tiers separate years over 23 % of the crop's area on average, and over 30 to 64 % for sorghum, pearl millet, soybean, cowpea, groundnut and beans sown in October. Most of the land where a tier was a constant is land where the crop is not grown. On Kenya's maize area, heat at these thresholds is rare: the moderate tier is almost never reached in 92 % of it for a March sowing and 67 % for an October one.

## What it asks

A heat tier is useful where it is reached in some years and not in others. A tier that is reached every year in a place describes the climate there, and one that is never reached describes nothing.

For each crop the check places the heat window of [decision 0007](../decisions/0007-heat-windows.md) in every year, counts the hot days in it, applies a day rule, and takes the share of years in which the rule is met, cell by cell. It then reports the share of land cells in which the tier is reached

- in at least nine years out of ten: **a constant**;
- in at most one year out of ten: **almost never**;
- **in between**: the tier separates years.

## What had to be assumed

| Assumed | Why | Effect |
|---|---|---|
| Sowing in dekad 9 (21 to 31 March) or dekad 29 (11 to 20 October), the same everywhere and every year | There is no season calendar yet (phase 2) | Windows are in the wrong place where seasons differ. The two dates stand for the long and the short rains |
| All 33,241 land cells of the box | There is no crop mask yet | Deserts and mountain tops count as much as farmland |
| Moderate: at least half of the window's days above the threshold. Severe and extreme: at least five days above it | Decision 0007 proposes a share for moderate and a count for extreme, and gives no numbers except five days | Other values would move the shares |
| The window starts and lasts the middle of the ranges in the Concern report, rounded to whole dekads | Decision 0007, open point 3 | |
| Thresholds as in the table on 23 Nov 2026 | The threshold table is being revised | |

## On corrected temperatures, 25 Nov 2026

Mean over the 68 combinations of crop, tier and sowing date, % of land cells:

| | Nearly every year | In between | Nearly never |
|---|---|---|---|
| Uncorrected (23 Nov) | 54 | 11 | 34 |
| Corrected | 42 | 13 | 45 |
| Corrected, moderate tiers (24) | 66 | 12 | 22 |
| Corrected, severe tiers (22) | 42 | 15 | 43 |
| Corrected, extreme tiers (22) | 17 | 10 | 73 |

The largest share in between for any combination rises from 20 % to 25 %. Cells move from "nearly every year" to "nearly never", as expected when the source is about 2 °C cooler; the band in between stays narrow. Rice (sown in October), bambara groundnut and sunflower are still a constant in about 90 % of cells; the extreme tiers of pearl millet, groundnut and soybean are now never reached.

**Other day rules.** Median share of land cells in between, over the combinations of each tier (largest in brackets):

| Moderate: share of the window's days above the threshold | In between |
|---|---|
| 25 % | 13 (17) |
| 50 % (decision 0007) | 13 (19) |
| 75 % | 13 (21) |
| 90 % | 17 (27) |

| Severe and extreme: days above the threshold | Severe | Extreme |
|---|---|---|
| 1 | 17 (27) | 17 (30) |
| 3 | 16 (25) | 13 (27) |
| 5 (decision 0007) | 16 (23) | 11 (25) |
| 10 | 15 (23) | 9 (22) |
| 15 | 15 (23) | 5 (20) |

No rule takes the median much above a sixth. A stricter rule moves cells from "every year" to "never" without widening the band in between. The reason is in the data: in Kenya a cell's daily maximum varies far less from one year to the next than from one place to another, so a fixed threshold mostly sorts places.

## Counted over the crop's area, 25 Nov 2026

Each cell counts by the crop's physical area there (MapSPAM 2020), so the shares are shares of the crop's area in the box. 11 crops have a MapSPAM code; bambara groundnut does not. Corrected temperatures, day rules of decision 0007. Mean over 62 combinations of crop, tier and sowing, %:

| | Nearly every year | In between | Nearly never |
|---|---|---|---|
| Over all land (same combinations) | 40 | 13 | 47 |
| Over the crop's area | 21 | 15 | 64 |
| Crop's area, moderate tiers (22) | 36 | 23 | 41 |
| Crop's area, severe tiers (20) | 18 | 15 | 68 |
| Crop's area, extreme tiers (20) | 8 | 7 | 85 |

Where a tier separates years over at least a fifth of the crop's area, and maize, % of the crop's area:

| Crop | Sown (dekad) | Tier | °C | Every year | In between | Never |
|---|---|---|---|---|---|---|
| Maize | 9 | moderate | 30 | 1 | 6 | 92 |
| Maize | 29 | moderate | 30 | 13 | 21 | 67 |
| Maize | 29 | severe | 33 | 7 | 15 | 78 |
| Pearl millet | 29 | moderate | 29 | 5 | 64 | 31 |
| Sorghum | 9 | moderate | 28 | 25 | 34 | 41 |
| Sorghum | 29 | moderate | 28 | 47 | 45 | 8 |
| Sorghum | 29 | severe | 32.5 | 6 | 29 | 65 |
| Soybean | 9 | moderate | 28 | 23 | 46 | 31 |
| Soybean | 29 | severe | 34 | 1 | 54 | 45 |
| Groundnut | 29 | moderate | 30 | 17 | 42 | 41 |
| Cowpea | 29 | moderate | 28 | 40 | 35 | 25 |
| Cowpea | 29 | severe | 31.5 | 11 | 35 | 54 |
| Common bean | 29 | severe | 29.3 | 20 | 34 | 47 |
| Rice | 9 | extreme | 30 | 18 | 58 | 23 |
| Yam | 9 | severe | 30.25 | 63 | 29 | 9 |

So the tiers are not only a map of the climate: where crops are grown they do separate years, mostly for the moderate tier and for the October sowing, which falls in the hottest months. The severe and extreme tiers are rarely reached on cropland. The sowing dates are still assumed, and the same everywhere.

## What it found on 23 Nov, before the correction

**1. The tiers mostly draw a map. They do little to separate years.** Over all 68 combinations of crop, tier and sowing date, 54 % of land cells reach the tier nearly every year, 34 % nearly never, and 11 % are in between. In no combination is more than 20 % of the land in between. Where a tier is reached depends on where the place is, far more than on what the year was like.

| Tier | Nearly every year | In between | Nearly never |
|---|---|---|---|
| Moderate (24 combinations) | 76 % | 10 % | 15 % |
| Severe (22) | 56 % | 13 % | 31 % |
| Extreme (22) | 30 % | 11 % | 59 % |

**2. Lowering the temperatures moves the map and does not change that.** The temperature source reads about 2 to 3 °C warmer than Kenyan weather stations ([daily sources](../data/daily-sources.md#against-weather-stations)). Raising every threshold by 3 °C, which gives the same counts as cooling the source by 3 °C, changes the means to 35 % nearly every year, 12 % in between and 54 % nearly never. The share in between stays near a tenth.

**3. Some tiers cannot work as they are.**

- *Rice.* With sowing in October the three rice tiers (26, 28 and 30 °C) are reached nearly every year in 95, 95 and 87 % of land cells. Decision 0007 already lists rice as too low.
- *Pearl millet and groundnut, extreme (43 °C).* Never reached in any cell, in either season. The highest daily maximum in 45 years is above 43 °C in 19 % of cells, so such days exist, but never five in one window.
- *Soybean, extreme (40 °C).* Reached nearly every year in 0 to 2 % of cells.
- *Bambara groundnut and sunflower, moderate (25 °C).* A constant in 81 to 97 % of cells.

**4. Rounding a threshold to the half-degree ladder moves the counts.** Days above the threshold per year, mean over land cells:

| Threshold in the table | At the exact value | Rounded down | Rounded up |
|---|---|---|---|
| 28.65 °C | 278 | 280 (28.5) | 268 (29) |
| 29.3 °C | 261 | 268 (29) | 255 (29.5) |
| 30.25 °C | 236 | 242 (30) | 228 (30.5) |
| 31.3 °C | 206 | 214 (31) | 200 (31.5) |
| 32.6 °C | 170 | 173 (32.5) | 158 (33) |

Rounding to the nearer rung changes the count by 2 to 6 days a year on average, and by up to 24 in single cells. The sources hold tenths, so "above 28.65" is counted at 28.6.

## What it means

- **Over all land, fixed thresholds draw a map of chronic heat; over the land where crops are grown, they also separate years.** Judging a tier over the crop's area, as the pipeline will through exposure, is what matters, and there the moderate tiers work as a hazard for several crops.
- **Thresholds relative to each place's normal are ruled out** (24 Nov 2026): crop limits are absolute temperatures.
- **The severe and extreme tiers are rarely reached on Kenyan cropland.** Whether that is right, or the thresholds or day rules are too strict, is for the review of decision 0007.
- **Maize in Kenya meets little heat at these thresholds**, because most of it is grown in the highlands.
- Still to come: sowing dates from a season calendar (phase 2), which move each window into the right weeks; then this check repeated as the test of the day rules that decision 0007 calls for.

## What it does not show

- How heat is spread within a crop's area beyond what MapSPAM's five arc-minute pixels show: each pixel's area is split equally between the cells in it.
- The right sowing dates. Kenya's seasons differ between the west, the highlands, the coast and the north.
- Whether the thresholds are right. It shows how often they are crossed, in a temperature source that reads warm.

## The full tables

Each cell of a table is: nearly every year / in between / nearly never, as % of land cells. "window" is the first dekad of the heat window and its length in dekads. The "+2" and "+3 degC" columns raise every threshold, which gives the same counts as a source that many degrees cooler.

Over the crop's area (MapSPAM 2020), corrected temperatures, 25 Nov 2026:

```text
kenya: 1981 to 2025, 33241 land cells. Share of the crop's physical area (MapSPAM 2020) (%) in which the tier is reached in at least 90% of years / in between / in at most 10%.
Rules: moderate, at least 50% of the window's days above the threshold; severe and extreme, at least 5 days above it.

crop               sown    window tier        degC         as is              +2 degC             +3 degC     
maize                 9      14+6 moderate      30     1.4/  6.4/ 92.2     0.1/  0.6/ 99.3     0.1/  0.3/ 99.7
maize                 9      14+6 severe        33     0.3/  1.2/ 98.4     0.0/  0.1/ 99.8     0.0/  0.1/ 99.9
maize                 9      14+6 extreme       36     0.0/  0.1/ 99.9     0.0/  0.0/100.0     0.0/  0.0/100.0
maize                29      34+6 moderate      30    12.6/ 20.9/ 66.5     5.9/  6.8/ 87.2     2.0/  6.0/ 92.0
maize                29      34+6 severe        33     6.9/ 15.1/ 77.9     0.5/  5.3/ 94.2     0.2/  1.0/ 98.9
maize                29      34+6 extreme       36     0.2/  1.0/ 98.9     0.0/  0.1/ 99.9     0.0/  0.0/100.0
pearl_millet          9      15+5 moderate      29     1.3/ 14.4/ 84.4     0.1/  0.5/ 99.4     0.0/  0.3/ 99.7
pearl_millet          9      15+5 severe        36     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet          9      15+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet         29      35+5 moderate      29     4.7/ 64.3/ 30.9     0.7/  6.5/ 92.8     0.6/  0.3/ 99.1
pearl_millet         29      35+5 severe        36     0.0/  0.3/ 99.7     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet         29      35+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
sorghum               9      13+6 moderate      28    24.9/ 33.7/ 41.3     4.4/ 11.1/ 84.5     2.3/  3.9/ 93.8
sorghum               9      13+6 severe      32.5     1.9/  4.4/ 93.7     0.2/  1.3/ 98.6     0.0/  0.2/ 99.8
sorghum               9      13+6 extreme       37     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
sorghum              29      33+6 moderate      28    47.2/ 44.6/  8.2    11.8/ 40.4/ 47.8     4.9/ 24.1/ 71.0
sorghum              29      33+6 severe      32.5     6.2/ 29.2/ 64.7     1.9/  5.1/ 93.0     0.2/  2.1/ 97.7
sorghum              29      33+6 extreme       37     0.1/  0.3/ 99.6     0.0/  0.0/100.0     0.0/  0.0/100.0
rice                  9      19+6 moderate      26    84.6/  8.7/  6.7    33.3/ 46.4/ 20.3    10.8/ 50.6/ 38.6
rice                  9      19+6 severe        28    78.4/ 15.2/  6.4    18.4/ 58.3/ 23.2     2.5/ 47.4/ 50.1
rice                  9      19+6 extreme       30    18.4/ 58.3/ 23.2     1.3/  8.4/ 90.2     0.0/  2.5/ 97.5
rice                 29      39+6 moderate      26    98.9/  1.1/  0.0    89.2/  9.4/  1.4    45.6/ 50.6/  3.7
rice                 29      39+6 severe        28    98.0/  2.0/  0.0    69.2/ 29.8/  0.9    31.1/ 65.3/  3.6
rice                 29      39+6 extreme       30    69.2/ 29.8/  0.9    19.1/ 67.4/ 13.5     9.2/ 41.6/ 49.2
common_bean           9      13+5 moderate      26    30.6/ 21.9/ 47.5     6.6/ 19.5/ 73.9     2.8/  8.2/ 89.0
common_bean           9      13+5 severe      29.3     5.3/ 24.8/ 69.9     0.5/  4.1/ 95.4     0.2/  2.5/ 97.3
common_bean           9      13+5 extreme     32.6     0.1/  1.0/ 98.9     0.0/  0.1/ 99.9     0.0/  0.1/ 99.9
common_bean          29      33+5 moderate      26    47.0/ 23.5/ 29.4    17.4/ 32.1/ 50.5     7.1/ 28.8/ 64.1
common_bean          29      33+5 severe      29.3    20.0/ 33.5/ 46.5     3.4/ 23.1/ 73.4     1.7/ 13.8/ 84.5
common_bean          29      33+5 extreme     32.6     0.9/  8.9/ 90.2     0.1/  0.6/ 99.3     0.1/  0.1/ 99.9
cowpea                9      13+4 moderate      28    36.4/ 26.3/ 37.2     7.0/ 22.7/ 70.3     1.9/ 10.5/ 87.6
cowpea                9      13+4 severe      31.5     2.7/ 23.3/ 74.0     0.3/  1.7/ 98.0     0.1/  0.5/ 99.5
cowpea                9      13+4 extreme       35     0.1/  0.3/ 99.7     0.0/  0.0/100.0     0.0/  0.0/100.0
cowpea               29      33+4 moderate      28    40.3/ 34.5/ 25.3    14.0/ 31.8/ 54.2     8.7/ 21.1/ 70.1
cowpea               29      33+4 severe      31.5    11.1/ 35.1/ 53.7     1.7/ 12.4/ 85.9     0.2/  3.8/ 96.0
cowpea               29      33+4 extreme       35     0.1/  1.2/ 98.7     0.0/  0.1/ 99.9     0.0/  0.0/100.0
groundnut             9      13+8 moderate      30     0.7/ 10.9/ 88.4     0.0/  0.5/ 99.5     0.0/  0.3/ 99.7
groundnut             9      13+8 severe      36.5     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut             9      13+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut            29      33+8 moderate      30    16.9/ 41.9/ 41.2     0.9/ 15.8/ 83.3     0.5/  5.7/ 93.8
groundnut            29      33+8 severe      36.5     0.1/  0.5/ 99.4     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut            29      33+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean               9      13+8 moderate      28    22.8/ 46.2/ 31.0     0.0/  6.9/ 93.1     0.0/  0.0/100.0
soybean               9      13+8 severe        34     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean               9      13+8 extreme       40     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean              29      33+8 moderate      28    71.1/ 21.6/  7.4    31.8/ 37.5/ 30.7    11.2/ 43.0/ 45.8
soybean              29      33+8 severe        34     0.5/ 54.2/ 45.2     0.0/  0.1/ 99.9     0.0/  0.0/100.0
soybean              29      33+8 extreme       40     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
potato                9      9+10 moderate      27     1.6/  2.5/ 95.9     0.4/  1.0/ 98.6     0.1/  0.7/ 99.2
potato                9      9+10 severe        32     0.1/  1.6/ 98.3     0.0/  0.2/ 99.8     0.0/  0.0/100.0
potato                9      9+10 extreme       37     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
potato               29     29+10 moderate      27     3.5/  6.6/ 89.9     1.1/  1.8/ 97.2     0.3/  1.5/ 98.3
potato               29     29+10 severe        32     0.2/  1.5/ 98.3     0.0/  0.1/ 99.9     0.0/  0.0/100.0
potato               29     29+10 extreme       37     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
yam                   9       9+8 moderate      28    59.9/ 19.2/ 20.9    45.8/ 12.2/ 42.0    34.0/ 15.5/ 50.5
yam                   9       9+8 severe     30.25    62.6/ 28.5/  8.8    47.1/ 21.6/ 31.3    39.1/ 20.2/ 40.7
yam                   9       9+8 extreme     32.5    41.6/ 22.4/ 36.0    19.4/ 25.1/ 55.5     1.4/ 33.4/ 65.2
yam                  29      29+8 moderate      28    62.8/ 19.0/ 18.2    46.5/ 13.6/ 39.9    37.8/ 13.6/ 48.6
yam                  29      29+8 severe     30.25    57.6/ 20.6/ 21.8    43.5/ 14.8/ 41.7    30.7/ 19.6/ 49.7
yam                  29      29+8 extreme     32.5    38.9/ 14.4/ 46.7     4.6/ 25.5/ 69.9     0.0/ 13.3/ 86.7
sunflower             9      17+6 moderate      25    40.3/ 22.6/ 37.1    24.8/  9.4/ 65.8    13.3/ 14.2/ 72.4
sunflower            29      37+6 moderate      25    90.6/  8.7/  0.7    59.7/ 31.9/  8.5    43.0/ 35.2/ 21.8
```

Over all land, corrected temperatures, 25 Nov 2026:

```text
kenya: 1981 to 2025, 33241 land cells. Share of land cells (%) in which the tier is reached in at least 90% of years / in between / in at most 10%.
Rules: moderate, at least 50% of the window's days above the threshold; severe and extreme, at least 5 days above it.

crop               sown    window tier        degC         as is              +2 degC             +3 degC     
maize                 9      14+6 moderate      30    34.5/ 13.6/ 51.9     6.0/ 22.6/ 71.4     0.6/ 14.0/ 85.5
maize                 9      14+6 severe        33    15.4/ 21.1/ 63.6     0.3/  8.1/ 91.6     0.0/  1.0/ 99.0
maize                 9      14+6 extreme       36     0.0/  1.0/ 99.0     0.0/  0.0/100.0     0.0/  0.0/100.0
maize                29      34+6 moderate      30    56.0/ 16.1/ 27.9    40.3/ 14.7/ 45.0    27.6/ 19.0/ 53.4
maize                29      34+6 severe        33    45.3/ 15.0/ 39.7    20.0/ 20.3/ 59.7     6.7/ 18.7/ 74.6
maize                29      34+6 extreme       36     6.7/ 18.7/ 74.6     0.0/  0.7/ 99.2     0.0/  0.0/100.0
pearl_millet          9      15+5 moderate      29    41.9/ 14.8/ 43.2    18.7/ 19.9/ 61.5     3.6/ 22.8/ 73.6
pearl_millet          9      15+5 severe        36     0.0/  0.8/ 99.1     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet          9      15+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet         29      35+5 moderate      29    64.3/ 16.5/ 19.2    50.1/ 13.9/ 36.0    41.9/ 14.7/ 43.4
pearl_millet         29      35+5 severe        36     6.7/ 18.7/ 74.6     0.0/  0.7/ 99.2     0.0/  0.0/100.0
pearl_millet         29      35+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
sorghum               9      13+6 moderate      28    54.5/ 12.3/ 33.3    37.5/ 12.9/ 49.6    26.9/ 14.9/ 58.1
sorghum               9      13+6 severe      32.5    25.5/ 17.5/ 56.9     1.0/ 18.6/ 80.5     0.1/  5.2/ 94.7
sorghum               9      13+6 extreme       37     0.0/  0.1/ 99.9     0.0/  0.0/100.0     0.0/  0.0/100.0
sorghum              29      33+6 moderate      28    69.3/ 16.3/ 14.4    53.2/ 17.2/ 29.6    45.0/ 16.1/ 38.9
sorghum              29      33+6 severe      32.5    46.6/ 16.0/ 37.4    21.0/ 22.3/ 56.7     6.5/ 23.2/ 70.2
sorghum              29      33+6 extreme       37     0.2/  5.7/ 94.1     0.0/  0.0/100.0     0.0/  0.0/100.0
rice                  9      19+6 moderate      26    66.9/ 11.4/ 21.7    48.7/ 15.0/ 36.3    37.6/ 17.8/ 44.6
rice                  9      19+6 severe        28    62.0/ 15.9/ 22.1    41.6/ 19.2/ 39.3    30.8/ 19.7/ 49.5
rice                  9      19+6 extreme       30    41.6/ 19.2/ 39.3    16.6/ 22.2/ 61.2     2.2/ 24.5/ 73.3
rice                 29      39+6 moderate      26    91.2/  5.2/  3.5    81.6/ 10.0/  8.5    72.9/ 14.3/ 12.8
rice                 29      39+6 severe        28    90.0/  6.0/  4.0    78.6/ 12.0/  9.4    70.1/ 16.2/ 13.7
rice                 29      39+6 extreme       30    78.6/ 12.0/  9.4    63.3/ 16.6/ 20.0    56.8/ 14.8/ 28.4
common_bean           9      13+5 moderate      26    70.9/ 11.3/ 17.7    55.2/ 12.8/ 32.0    46.7/ 13.4/ 39.9
common_bean           9      13+5 severe      29.3    53.8/ 15.7/ 30.6    37.6/ 15.0/ 47.3    31.3/ 16.1/ 52.6
common_bean           9      13+5 extreme     32.6    24.2/ 18.0/ 57.7     1.0/ 18.6/ 80.5     0.1/  5.2/ 94.7
common_bean          29      33+5 moderate      26    84.1/  8.0/  7.8    67.8/ 17.4/ 14.8    59.7/ 19.0/ 21.3
common_bean          29      33+5 severe      29.3    69.6/ 16.7/ 13.8    53.5/ 17.9/ 28.5    47.5/ 16.8/ 35.8
common_bean          29      33+5 extreme     32.6    42.2/ 17.2/ 40.6    12.6/ 27.2/ 60.2     4.2/ 21.6/ 74.2
cowpea                9      13+4 moderate      28    55.9/ 13.4/ 30.7    40.1/ 12.9/ 46.9    31.2/ 13.8/ 55.0
cowpea                9      13+4 severe      31.5    35.7/ 15.5/ 48.8    10.1/ 23.3/ 66.6     0.9/ 18.6/ 80.5
cowpea                9      13+4 extreme       35     0.3/ 10.8/ 88.9     0.0/  0.1/ 99.9     0.0/  0.0/100.0
cowpea               29      33+4 moderate      28    66.2/ 18.5/ 15.3    49.7/ 19.4/ 30.9    41.1/ 19.0/ 39.9
cowpea               29      33+4 severe      31.5    47.1/ 19.1/ 33.8    23.2/ 23.9/ 52.9     6.6/ 28.7/ 64.7
cowpea               29      33+4 extreme       35     3.6/ 25.4/ 71.1     0.0/  2.0/ 97.9     0.0/  0.1/ 99.9
groundnut             9      13+8 moderate      30    35.0/ 12.6/ 52.4     6.4/ 21.7/ 71.8     0.6/ 13.1/ 86.3
groundnut             9      13+8 severe      36.5     0.0/  0.6/ 99.4     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut             9      13+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut            29      33+8 moderate      30    56.0/ 16.3/ 27.7    40.2/ 14.9/ 45.0    27.5/ 18.9/ 53.5
groundnut            29      33+8 severe      36.5     6.1/ 21.6/ 72.3     0.0/  3.2/ 96.8     0.0/  0.2/ 99.8
groundnut            29      33+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean               9      13+8 moderate      28    52.7/ 12.3/ 34.9    35.0/ 12.6/ 52.4    22.7/ 16.4/ 60.9
soybean               9      13+8 severe        34     4.0/ 23.4/ 72.6     0.0/  1.5/ 98.5     0.0/  0.1/ 99.8
soybean               9      13+8 extreme       40     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean              29      33+8 moderate      28    72.1/ 14.5/ 13.4    56.0/ 16.3/ 27.7    48.3/ 14.7/ 37.0
soybean              29      33+8 severe        34    39.6/ 17.3/ 43.0    11.1/ 24.3/ 64.7     3.4/ 15.1/ 81.5
soybean              29      33+8 extreme       40     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
bambara_groundnut     9      14+8 moderate      25    75.1/ 10.1/ 14.8    59.7/ 12.5/ 27.8    51.1/ 13.3/ 35.5
bambara_groundnut     9      14+8 severe      28.5    59.6/ 15.8/ 24.6    42.9/ 16.1/ 41.0    34.7/ 15.2/ 50.1
bambara_groundnut     9      14+8 extreme       32    29.8/ 15.8/ 54.4     2.3/ 21.8/ 75.9     0.3/  8.2/ 91.5
bambara_groundnut    29      34+8 moderate      25    91.2/  4.7/  4.1    82.1/  8.8/  9.0    74.3/ 13.2/ 12.5
bambara_groundnut    29      34+8 severe      28.5    85.7/  8.3/  5.9    70.5/ 16.4/ 13.0    63.1/ 18.0/ 18.9
bambara_groundnut    29      34+8 extreme       32    59.8/ 17.5/ 22.7    43.7/ 16.5/ 39.8    33.6/ 17.9/ 48.5
potato                9      9+10 moderate      27    66.1/ 13.1/ 20.9    49.9/ 13.2/ 36.8    42.5/ 12.9/ 44.7
potato                9      9+10 severe        32    48.0/ 19.5/ 32.5    30.3/ 23.0/ 46.8    18.4/ 26.1/ 55.6
potato                9      9+10 extreme       37     1.1/ 19.1/ 79.8     0.0/  1.1/ 98.9     0.0/  0.2/ 99.8
potato               29     29+10 moderate      27    79.0/ 10.1/ 11.0    61.1/ 17.0/ 21.9    52.3/ 16.6/ 31.1
potato               29     29+10 severe        32    54.5/ 14.1/ 31.4    33.4/ 17.0/ 49.6    17.0/ 21.4/ 61.6
potato               29     29+10 extreme       37     0.3/  6.9/ 92.8     0.0/  0.0/100.0     0.0/  0.0/100.0
yam                   9       9+8 moderate      28    60.0/ 14.2/ 25.8    45.0/ 13.5/ 41.5    36.6/ 14.0/ 49.4
yam                   9       9+8 severe     30.25    61.2/ 20.9/ 17.9    48.0/ 19.5/ 32.5    41.2/ 19.5/ 39.3
yam                   9       9+8 extreme     32.5    45.1/ 19.1/ 35.8    24.3/ 24.8/ 50.9    10.3/ 29.5/ 60.3
yam                  29      29+8 moderate      28    69.5/ 14.5/ 16.0    51.2/ 16.9/ 31.9    41.4/ 17.2/ 41.4
yam                  29      29+8 severe     30.25    65.6/ 15.4/ 19.0    48.9/ 16.2/ 34.9    38.9/ 16.7/ 44.4
yam                  29      29+8 extreme     32.5    44.5/ 15.9/ 39.6    16.7/ 22.2/ 61.2     2.9/ 23.1/ 74.0
sunflower             9      17+6 moderate      25    72.9/ 10.7/ 16.4    57.5/ 12.4/ 30.1    48.0/ 14.0/ 38.0
sunflower            29      37+6 moderate      25    92.9/  4.3/  2.8    85.0/  8.6/  6.4    79.0/ 11.2/  9.8
```

Uncorrected, 23 Nov 2026:

```text
kenya: 1981 to 2025, 33241 land cells. Share of land cells (%) in which the tier is reached in at least 90% of years / in between / in at most 10%.
Rules: moderate, at least 50% of the window's days above the threshold; severe and extreme, at least 5 days above it.

crop               sown    window tier        degC         as is              +2 degC             +3 degC     
maize                 9      14+6 moderate      30    48.5/ 13.2/ 38.3    35.9/ 10.4/ 53.7    25.3/ 14.7/ 60.0
maize                 9      14+6 severe        33    39.3/ 11.6/ 49.1    20.8/ 16.5/ 62.7    10.5/ 16.6/ 72.9
maize                 9      14+6 extreme       36    10.5/ 16.6/ 72.9     0.2/  7.9/ 91.9     0.0/  1.6/ 98.4
maize                29      34+6 moderate      30    66.1/ 16.7/ 17.3    51.9/ 13.9/ 34.2    46.0/ 12.5/ 41.5
maize                29      34+6 severe        33    57.9/ 13.9/ 28.1    43.8/ 12.5/ 43.7    35.9/ 11.3/ 52.8
maize                29      34+6 extreme       36    35.9/ 11.3/ 52.8    13.4/ 16.2/ 70.3     6.0/ 10.6/ 83.3
pearl_millet          9      15+5 moderate      29    55.2/ 13.9/ 30.9    41.5/ 10.2/ 48.4    34.3/ 11.2/ 54.5
pearl_millet          9      15+5 severe        36     6.8/ 16.8/ 76.4     0.1/  5.6/ 94.3     0.0/  0.7/ 99.3
pearl_millet          9      15+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
pearl_millet         29      35+5 moderate      29    74.6/ 13.4/ 11.9    60.5/ 14.8/ 24.8    53.3/ 13.8/ 32.9
pearl_millet         29      35+5 severe        36    35.6/ 11.6/ 52.8    13.3/ 16.4/ 70.3     6.0/ 10.6/ 83.4
pearl_millet         29      35+5 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
sorghum               9      13+6 moderate      28    66.8/ 10.5/ 22.7    50.1/ 12.8/ 37.1    44.3/  9.1/ 46.6
sorghum               9      13+6 severe      32.5    43.5/ 11.3/ 45.2    27.7/ 14.2/ 58.0    17.7/ 17.3/ 65.0
sorghum               9      13+6 extreme       37     4.8/ 14.8/ 80.4     0.0/  2.0/ 98.0     0.0/  0.1/ 99.9
sorghum              29      33+6 moderate      28    81.0/  9.7/  9.4    63.9/ 18.0/ 18.0    56.5/ 16.9/ 26.6
sorghum              29      33+6 severe      32.5    59.0/ 15.5/ 25.5    44.9/ 12.8/ 42.3    37.3/ 11.8/ 50.9
sorghum              29      33+6 extreme       37    20.3/ 17.0/ 62.7     2.2/ 12.4/ 85.5     0.2/  6.1/ 93.7
rice                  9      19+6 moderate      26    76.7/  9.2/ 14.1    63.3/ 11.0/ 25.7    53.6/ 14.2/ 32.2
rice                  9      19+6 severe        28    73.4/ 12.3/ 14.2    58.5/ 14.5/ 27.1    47.8/ 17.9/ 34.3
rice                  9      19+6 extreme       30    58.5/ 14.5/ 27.1    41.1/ 14.7/ 44.2    32.7/ 13.1/ 54.2
rice                 29      39+6 moderate      26    95.4/  2.9/  1.6    88.4/  7.2/  4.4    83.3/  9.0/  7.7
rice                 29      39+6 severe        28    94.7/  3.4/  1.9    86.7/  8.3/  5.0    80.4/ 11.1/  8.5
rice                 29      39+6 extreme       30    86.7/  8.3/  5.0    73.5/ 13.6/ 12.8    67.2/ 14.4/ 18.4
common_bean           9      13+5 moderate      26    79.6/  9.7/ 10.7    67.2/ 10.8/ 21.9    57.9/ 14.4/ 27.6
common_bean           9      13+5 severe      29.3    66.3/ 12.7/ 21.0    50.6/ 14.5/ 34.9    46.2/ 12.9/ 40.9
common_bean           9      13+5 extreme     32.6    42.9/ 11.0/ 46.1    27.6/ 14.3/ 58.0    17.7/ 17.4/ 65.0
common_bean          29      33+5 moderate      26    89.8/  6.2/  4.0    79.9/ 10.5/  9.6    71.2/ 15.5/ 13.3
common_bean          29      33+5 severe      29.3    80.8/ 10.6/  8.7    64.9/ 17.5/ 17.6    59.6/ 17.6/ 22.8
common_bean          29      33+5 extreme     32.6    54.7/ 17.2/ 28.2    41.9/ 13.1/ 45.0    33.7/ 12.5/ 53.8
cowpea                9      13+4 moderate      28    68.1/ 10.7/ 21.2    51.6/ 14.1/ 34.3    45.8/  9.7/ 44.5
cowpea                9      13+4 severe      31.5    49.1/ 14.0/ 36.8    37.4/ 11.3/ 51.3    27.5/ 14.5/ 58.0
cowpea                9      13+4 extreme       35    22.5/ 16.4/ 61.1     4.6/ 15.0/ 80.4     0.3/  8.9/ 90.8
cowpea               29      33+4 moderate      28    78.6/ 11.6/  9.9    61.0/ 20.1/ 18.9    53.2/ 19.0/ 27.7
cowpea               29      33+4 severe      31.5    58.8/ 19.6/ 21.6    44.5/ 16.5/ 39.0    38.0/ 13.0/ 49.0
cowpea               29      33+4 extreme       35    33.9/ 12.8/ 53.3    11.0/ 21.2/ 67.8     2.2/ 19.4/ 78.4
groundnut             9      13+8 moderate      30    48.8/ 12.4/ 38.9    36.2/  9.7/ 54.2    25.6/ 13.8/ 60.6
groundnut             9      13+8 severe      36.5     8.3/ 16.2/ 75.5     0.1/  6.0/ 93.9     0.0/  0.4/ 99.6
groundnut             9      13+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
groundnut            29      33+8 moderate      30    66.2/ 16.6/ 17.2    51.7/ 14.4/ 33.9    45.7/ 12.9/ 41.5
groundnut            29      33+8 severe      36.5    34.9/ 13.4/ 51.6    13.2/ 17.4/ 69.4     6.5/ 12.7/ 80.7
groundnut            29      33+8 extreme       43     0.0/  0.0/100.0     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean               9      13+8 moderate      28    65.6/ 10.4/ 24.0    48.8/ 12.4/ 38.9    42.9/  9.1/ 48.1
soybean               9      13+8 severe        34    33.7/ 11.6/ 54.7    12.8/ 17.3/ 70.0     4.8/ 14.9/ 80.3
soybean               9      13+8 extreme       40     0.0/  0.1/ 99.9     0.0/  0.0/100.0     0.0/  0.0/100.0
soybean              29      33+8 moderate      28    83.0/  8.5/  8.6    66.2/ 16.6/ 17.2    59.2/ 15.5/ 25.3
soybean              29      33+8 severe        34    53.2/ 15.1/ 31.7    39.1/ 14.1/ 46.8    29.9/ 13.9/ 56.3
soybean              29      33+8 extreme       40     2.3/ 11.5/ 86.2     0.0/  0.5/ 99.5     0.0/  0.0/100.0
bambara_groundnut     9      14+8 moderate      25    82.7/  8.9/  8.4    71.6/  8.7/ 19.7    64.5/ 10.8/ 24.7
bambara_groundnut     9      14+8 severe      28.5    71.8/ 11.0/ 17.2    54.4/ 17.2/ 28.4    48.3/ 14.7/ 37.0
bambara_groundnut     9      14+8 extreme       32    45.4/ 12.7/ 41.9    31.5/ 12.8/ 55.7    21.3/ 16.1/ 62.6
bambara_groundnut    29      34+8 moderate      25    95.6/  2.6/  1.9    88.5/  6.8/  4.6    84.2/  8.1/  7.7
bambara_groundnut    29      34+8 severe      28.5    90.9/  6.1/  3.0    81.2/ 10.8/  8.0    73.3/ 14.5/ 12.2
bambara_groundnut    29      34+8 extreme       32    70.1/ 15.4/ 14.5    56.2/ 15.0/ 28.8    49.1/ 15.1/ 35.7
potato                9      9+10 moderate      27    77.0/  9.3/ 13.6    61.3/ 13.8/ 24.9    53.0/ 14.1/ 32.8
potato                9      9+10 severe        32    58.3/ 19.2/ 22.5    46.2/ 17.6/ 36.2    39.8/ 17.1/ 43.1
potato                9      9+10 extreme       37    25.1/ 17.3/ 57.6     4.9/ 22.2/ 72.9     0.5/ 14.6/ 84.9
potato               29     29+10 moderate      27    87.1/  6.8/  6.1    73.8/ 12.5/ 13.6    64.3/ 16.2/ 19.5
potato               29     29+10 severe        32    67.0/ 13.1/ 19.9    49.7/ 14.4/ 36.0    42.8/ 11.5/ 45.7
potato               29     29+10 extreme       37    24.1/ 14.2/ 61.7     3.4/ 12.9/ 83.7     0.2/  7.5/ 92.3
yam                   9       9+8 moderate      28    72.2/ 10.5/ 17.3    54.7/ 15.6/ 29.7    49.4/ 11.6/ 38.9
yam                   9       9+8 severe     30.25    72.3/ 16.6/ 11.1    58.2/ 19.3/ 22.5    52.3/ 18.3/ 29.4
yam                   9       9+8 extreme     32.5    54.6/ 19.3/ 26.2    42.8/ 17.5/ 39.7    36.6/ 16.8/ 46.7
yam                  29      29+8 moderate      28    81.0/  8.9/ 10.1    63.5/ 16.5/ 20.1    54.2/ 17.6/ 28.2
yam                  29      29+8 severe     30.25    77.8/ 10.0/ 12.2    61.6/ 15.4/ 23.0    52.6/ 16.5/ 30.8
yam                  29      29+8 extreme     32.5    56.5/ 16.8/ 26.7    41.8/ 11.7/ 46.5    34.2/ 11.0/ 54.8
sunflower             9      17+6 moderate      25    81.1/  9.2/  9.7    69.5/  9.4/ 21.1    62.5/ 10.9/ 26.6
sunflower            29      37+6 moderate      25    96.5/  2.2/  1.3    90.3/  6.5/  3.1    86.7/  8.1/  5.2
```
