# 0006 Heat tiers from crop temperature bands

**Status:** Structure accepted, 20 Nov 2026. Numbers open. Partly superseded on 21 Nov 2026 by [decision 0007](0007-heat-windows.md): tiers are evaluated on one heat window per crop, not per growth stage. That record also proposes a day rule per tier in place of the shared one. The temperature bands below stand.

## Context

Heat is classified at three severities. The crop thresholds come from Concern Worldwide (2017), *Crop weather and climate vulnerability profiles*, which builds on del Rio and Simpson (2014), *Review of fifteen crops cultivated in the Sahel*. For each growth stage of 16 crops the report gives:

- an **optimum daytime temperature range**;
- a **maximum**, which it defines as a ceiling (lethal) temperature.

The report defines no severity classes. Two anchors per stage have to give three tiers.

## Decision

Tiers are **temperature bands**, evaluated per growth stage, with one day rule shared by all tiers.

| Tier | Counts days with maximum temperature above |
|---|---|
| Moderate | the upper end of the stage's optimum range |
| Severe | a point between the optimum upper end and the ceiling |
| Extreme | the stage's ceiling |

A stage is hit at a tier when the days counted exceed a set share of the days in that stage. A season takes the highest tier reached in any stage.

Example, maize at flowering: optimum upper end 33 °C, ceiling 37 °C, so moderate counts days above 33 °C and extreme counts days above 37 °C.

## Open

1. **The severe threshold.** The midpoint is the starting proposal.
2. **The day share.** The earlier pipeline used 7 days a month, about 23 % of days, for its moderate class.
3. **Daily maximum against daytime temperature.** The climate data gives the daily maximum. The report's "daytime" temperature is not defined precisely, and a daily maximum runs higher. An offset may be needed.

All three are set after the candidates are run on the Kenya cube. The test is that the tiers fire at clearly different frequencies. A moderate tier that is reached almost every year in hot lowlands is a constant, not a hazard.

## Consequences

- Tiers nest by construction: a day above the ceiling is also above the other two thresholds.
- Hot days are counted per stage window (season start plus cumulative stage days), so the index cube gains a `stage` dimension.
- The stage durations also give the crop cycle length needed by [decision 0004](0004-season-assignment.md).
- The temperature ladder of [decision 0002](0002-dekadal-cube.md) must cover about 24 to 49 °C. Several thresholds are not whole degrees (27.5, 38.5, 45.5), and a midpoint often is not. Either the ladder steps by 0.5 °C, or the cube stores counts only for the distinct thresholds the crops need. Decide with the size measurements in phase 1.
- The threshold table in the earlier repository (`metadata/crop_climate_profiles.xlsx`) cannot be used as it is. It has blank cells for 8 of 16 crops, stage timing columns that repeat the durations, five crops without a MapSPAM code, no night-time values, and maize maxima that may not match the report's figure. It is to be rebuilt and checked against the report, figure by figure.
- Heat degree-days above the optimum are available from the same ladder at no extra cost, and are the closest link to yield evidence for maize. They stay an option for a later version.
- The report is © Concern Worldwide 2017. The terms for republishing its table are to be recorded in the licence register before release.

## Corrections

- 21 Nov 2026: the maize example first gave an optimum upper end of 30 °C, a value from the earlier workbook that belongs to a different stage. The figure gives 33 °C. The table has since been rebuilt, see [crop temperature thresholds](../data/crop-temperature-thresholds.md). It shows that 28 of 84 stages have no usable ceiling, and that 14 of the 36 distinct optimum and ceiling values are not whole degrees. Five of those are not on half degrees either: 31.3, 33.1, 35.3 and 40.1 from rice indica, and 32.6 from common bean.
