# 0007 Heat windows: where in the season heat is judged

**Status:** Accepted, 21 Nov 2026: the window structure, the stages in each window and the lowest-value rule. The day rule per tier is proposed. Numbers open.

This record supersedes one part of [decision 0006](0006-heat-tiers.md): that tiers are evaluated per growth stage. It proposes to replace a second part, the one day rule shared by all tiers. The temperature bands of 0006 stand.

## Context

Decision 0006 counted hot days in every growth stage, six or seven windows per crop, and gave a season the highest tier reached in any stage. Two problems followed.

1. **Timing.** A stage lasts 10 to 20 days. The season start in a cell is known to within a few weeks at best. A window shorter than the error in its start date measures the wrong days.
2. **One value per crop is what the pipeline needs.** The first version classifies a season, not a stage.

The simple answers are both wrong for a crop grown for its seed:

- A **season-wide average** of the stage values mixes the limits for germination and seedling growth (ceilings of 40 to 49 °C in the seed crops) with the limits for flowering (33 to 43 °C). For maize it gives a ceiling of 37.7 °C, above the 36 to 37 °C the report gives for flowering and kernel development.
- The **strictest stage applied to the whole season** counts hot days in the vegetative phase as if they fell at flowering.

## What the literature says

Stage sensitivity to heat is not even. The statements below are taken from the abstracts of the papers cited, read on 21 Nov 2026 unless the reference list says otherwise.

**The reproductive phase is the most sensitive.** Pollination is among the stages most sensitive to temperature extremes across species (Hatfield and Prueger 2015). Even a single hot day can be fatal to reproductive success, with pollen development and fertilisation often the most sensitive steps (Zinn et al. 2010). Seed yields are particularly sensitive to brief hot episodes that coincide with flowering, which reduce the number of seeds or grains (Wheeler et al. 2000; Prasad et al. 2017). Barnabás et al. (2008) review the same processes in cereals under heat and drought. For maize, rice and wheat, anthesis and ripening are the most temperature-sensitive stages (Sánchez et al. 2014), and heat around flowering and during grain filling is what reduces cereal yields (Eyshi Rezaei et al. 2015).

**Experiments on the crops in the table agree.**

| Crop | Finding | Source |
|---|---|---|
| Maize | Heating to about 33 to 40 °C at ear level for 15 days cut harvestable kernels by 52 % when applied just before silking and by 75 % during silking | Rattalino Edreira et al. 2011 |
| Maize | Heat reduces grain yield mainly through pollen viability, which sets kernel number | Lizaso et al. 2018 |
| Sorghum | Ten days at 40/30 °C (day/night) caused the largest losses of seed set and yield at flowering and in the 10 days before it. After flowering it still reduced yield, more so early in seed development | Prasad et al. 2008 |
| Pearl millet | Seed set began to fall when daily maximum air temperature reached 42 °C at flowering, and fell to 20 % at 46 °C | Gupta et al. 2015 |
| Rice | Sterility is induced largely on the day of flowering. The temperature causing 20 % sterility was 32 to 36.5 °C depending on variety. High temperature after anthesis had little effect on fertility | Satake and Yoshida 1978 |
| Rice | One hour or less at a tissue temperature of 33.7 °C or more at anthesis caused sterility | Jagadish et al. 2007 |
| Groundnut | Days at 38 °C reduced peg and pod numbers when they fell between 6 days before and 15 days after flowering, most at 9 days after | Prasad et al. 1999 |
| Common bean | 32/27 °C applied in the 1 to 13 days before anthesis gave abnormal pollen and anthers that did not open in a heat-sensitive genotype | Porch and Jahn 2001 |
| Cowpea | Nights at 30 °C during floral development caused male sterility and no pod set. The most sensitive point was 9 to 7 days before anthesis | Ahmed et al. 1992 |
| Soybean | 38/28 °C for 14 days at flowering reduced pollen germination and pod set | Djanaguiraman et al. 2013 |
| Potato | Develops best at about 20 °C. The response to 35/25 °C depends on growth stage: the earlier the heat, the larger the loss of growth and yield | Rykaczewska 2015 |

**Two kinds of damage.**

- *Acute.* A few hot days at flowering cause a loss that the crop cannot recover (Zinn et al. 2010; Jagadish et al. 2007; Satake and Yoshida 1978).
- *Chronic.* Yields of maize and soybean rise with temperature up to 29 and 30 °C and fall steeply above, measured over the whole distribution of temperatures in the growing season (Schlenker and Roberts 2009). Lobell et al. (2011) report the same shape for maize in African trials, as degree-days above 30 °C.

**Others have classified heat this way.** Gourdji et al. (2013) counted days above a critical temperature in the reproductive period of maize, rice, soybean and wheat, and reported the crop area with at least five such days. They found that trends in this exposure correspond only weakly (r = 0.19) with trends in mean growing-season temperature, so it has to be measured separately. Teixeira et al. (2013) mapped the risk from short hot episodes in the reproductive period for the same four crops. Deryng et al. (2014) added heat stress at anthesis to a global crop model.

**Roots and tubers.** Cassava, sweet potato and yam are harvested for a storage organ that grows over months. The yield does not pass through pollination, so the seed-set mechanism above does not apply to them. Cassava is noted for tolerating stressful environments and for high rates of photosynthesis at high temperature (El-Sharkawy 2004). The Concern report describes the temperature needs of cassava and sweet potato as roughly constant through the cycle.

## Decision

**Each crop has one heat window.** Accepted.

| Crops | Window |
|---|---|
| Harvested for a seed: cereals, legumes, sunflower | **Reproductive**: flowering to the end of grain, pod or seed filling |
| Harvested for a root or tuber: cassava, potato, sweet potato, yam | **Whole season**: every stage |

Sunflower, an oilseed, is placed with the seed crops by the same reasoning. Potato is placed with the tubers, with the reservation in open point 6.

**Which stages make up the reproductive window.** Accepted.

The window starts at the stage in which the crop flowers. Where the report draws a short stage just before flowering (maize tasselling, rice heading) that stage is included, because the experiments above show damage in the one to two weeks before flowering. The window ends with grain, pod or seed filling. A stage that is ripening or maturation alone is left out.

**One set of thresholds per window.** Accepted.

The pipeline cannot tell which stage of the window a hot day falls in. So a day counts when it is too hot for any of them:

| Tier | Counts days with maximum temperature above |
|---|---|
| Moderate | the lowest optimum upper end among the window's stages |
| Severe | a point between the moderate and extreme thresholds (as in 0006) |
| Extreme | the lowest ceiling among the window's stages |

Stages whose values are soil temperatures are left out. Where no stage in the window has a ceiling, the crop has a moderate tier only.

The alternative, a duration-weighted mean, was rejected for the reproductive window. It would raise the sorghum ceiling from 37 °C, the report's value at anthesis, to 39 °C, and so average away the limit at the most sensitive stage.

**Each tier has its own day rule.** Proposed, not yet agreed. It would replace the single shared rule of 0006.

- Moderate measures chronic exposure: a share of the days in the window.
- Extreme measures acute exposure: a small number of days. Five days, after Gourdji et al. (2013), is the starting proposal.
- A season takes the highest tier reached.

## Result

From `uv run cc4a-hazards heat-windows` on 21 Nov 2026, with the severe threshold at the midpoint. All values in °C.

| Crop | Window | Stages in the window | Starts, days after sowing | Lasts, days | Moderate | Severe | Extreme |
|---|---|---|---|---|---|---|---|
| Maize | Reproductive | Tasselling; flowering; kernel development | 40 to 65 | 50 to 65 | 30 | 33 | 36 |
| Pearl millet | Reproductive | Flowering and seed formation; grain filling and ripening | 44 to 82 | 30 to 73 | 29 | 36 | 43 |
| Sorghum | Reproductive | Floral initiation and anthesis; blooming and soft dough | 35 to 50 | 50 to 60 | 28 | 32.5 | 37 |
| Rice | Reproductive | Heading; anthesis; grain filling and ripening | 60 to 130 | 40 to 70 | 26 | 28 | 30 |
| Rice indica | Reproductive | Anthesis; grain filling | not given | not given | 26 | 28.65 | 31.3 |
| Common bean | Reproductive | Flowering and pod setting; pod development and bean filling | 35 to 40 | 40 to 55 | 26 | 29.3 | 32.6 |
| Cowpea | Reproductive | Flowering; pod formation and maturation | 35 to 45 | 35 or more | 28 | 31.5 | 35 |
| Groundnut | Reproductive | Flowering and peg formation; pod formation and maturation | 35 to 55 | 70 to 95 | 30 | 36.5 | 43 |
| Pigeon pea | Reproductive | Flowering | not given | not given | 26 | 33 | 40 |
| Soybean | Reproductive | Flowering; pod development | 40 to 50 | 65 to 90 | 28 | 34 | 40 |
| Bambara groundnut | Reproductive | Flowering; pod development | 37 to 68 | 63 to 97 | 25 | 28.5 | 32 |
| Sunflower | Reproductive | First to last anthesis; embryo filling | 75 | 55 | 25 | none | none |
| Cassava | Whole season | All six | not given | not given | 27 | none | none |
| Potato | Whole season | All four, of which one is an air temperature | 0 | 75 to 120 | 27 | 32 | 37 |
| Sweet potato | Whole season | All six | not given | not given | 28 | none | none |
| Yam | Whole season | All four | 0 | 85 or more | 28 | 30.25 | 32.5 |

**A rough check against the experiments.** The temperatures that caused damage in the experiments above fall in or above the severe band for maize (33 to 40 °C against a band from 33 °C), sorghum (40 °C against a ceiling of 37 °C), common bean (32 °C against 29.3 to 32.6 °C), soybean (38 °C against 34 to 40 °C) and groundnut (38 °C against 36.5 to 43 °C). For pearl millet the report's ceiling at flowering, 43 °C, sits one degree above the 42 °C at which seed set began to fall. These are single cultivars in controlled conditions, so this is a check that the bands are in the right place, not a validation.

## Comparison with EcoCrop

Added 22 Nov 2026. It changes nothing in the decision above.

The earlier Atlas pipeline took its crop heat thresholds from the FAO EcoCrop database, in the copy kept as `metadata/ecocrop.csv` in the `hazards_prototype` repository. EcoCrop gives each species one optimum temperature range and one absolute range. It has no growth stages. It holds expert knowledge of the conditions a species grows in, and is used with a simple model to map climatic suitability (Ramirez-Villegas et al. 2013). The Atlas pipeline made tiers from it in the same way as decision 0006: moderate above the optimum maximum, extreme above the absolute maximum, severe halfway between.

The EcoCrop species are those the Atlas pipeline matched to each MapSPAM crop, so yam is *Dioscorea rotundata*. Two are added here: *Vigna subterranea* for Bambara groundnut, and the entry for *Oryza sativa* ssp. *indica* for the rice indica profile.

**Thresholds.** The EcoCrop columns are the tiers as the Atlas pipeline set them. The window columns are the thresholds of this record, with the difference from EcoCrop in brackets. All values in °C.

| Crop | Moderate, EcoCrop | Moderate, window | Severe, EcoCrop | Severe, window | Extreme, EcoCrop | Extreme, window |
|---|---|---|---|---|---|---|
| Maize | 33 | 30 (−3) | 40 | 33 (−7) | 47 | 36 (−11) |
| Pearl millet | 35 | 29 (−6) | 37.5 | 36 (−1.5) | 40 | 43 (+3) |
| Sorghum | 35 | 28 (−7) | 37.5 | 32.5 (−5) | 40 | 37 (−3) |
| Rice | 30 | 26 (−4) | 33 | 28 (−5) | 36 | 30 (−6) |
| Rice indica | 35 | 26 (−9) | 36.5 | 28.65 (−7.85) | 38 | 31.3 (−6.7) |
| Common bean | 25 | 26 (+1) | 28.5 | 29.3 (+0.8) | 32 | 32.6 (+0.6) |
| Cowpea | 35 | 28 (−7) | 37.5 | 31.5 (−6) | 40 | 35 (−5) |
| Groundnut | 32 | 30 (−2) | 38.5 | 36.5 (−2) | 45 | 43 (−2) |
| Pigeon pea | 38 | 26 (−12) | 41.5 | 33 (−8.5) | 45 | 40 (−5) |
| Soybean | 33 | 28 (−5) | 35.5 | 34 (−1.5) | 38 | 40 (+2) |
| Bambara groundnut | 30 | 25 (−5) | 34 | 28.5 (−5.5) | 38 | 32 (−6) |
| Sunflower | 34 | 25 (−9) | 39.5 | none | 45 | none |
| Cassava | 29 | 27 (−2) | 32 | none | 35 | none |
| Potato | 25 | 27 (+2) | 27.5 | 32 (+4.5) | 30 | 37 (+7) |
| Sweet potato | 28 | 28 (0) | 33 | none | 38 | none |
| Yam | 32 | 28 (−4) | 35 | 30.25 (−4.75) | 38 | 32.5 (−5.5) |

| Tier | Profiles compared | Window lower | Equal | Window higher | Mean difference |
|---|---|---|---|---|---|
| Moderate | 16 | 13 | 1 | 2 | −4.5 |
| Severe | 13 | 11 | 0 | 2 | −3.8 |
| Extreme | 13 | 9 | 0 | 4 | −2.9 |

**Midpoints of the optimum ranges.** For the Concern table the midpoint is the mean, over the air-temperature stages, of the midpoint of each stage's optimum day range. Stages are not weighted by their length. All values in °C.

| Crop | EcoCrop optimum range | EcoCrop midpoint | Concern, all stages | Difference | Concern, window stages | Difference |
|---|---|---|---|---|---|---|
| Maize | 18 to 33 | 25.5 | 27.6 | +2.1 | 27.3 | +1.8 |
| Pearl millet | 25 to 35 | 30 | 27.8 | −2.2 | 26.5 | −3.5 |
| Sorghum | 22 to 35 | 28.5 | 28.3 | −0.2 | 27.0 | −1.5 |
| Rice | 20 to 30 | 25 | 27.5 | +2.5 | 27.2 | +2.2 |
| Rice indica | 25 to 35 | 30 | 26.7 | −3.3 | 25.3 | −4.7 |
| Common bean | 16 to 25 | 20.5 | 23.0 | +2.5 | 24.1 | +3.6 |
| Cowpea | 25 to 35 | 30 | 28.3 | −1.7 | 27.3 | −2.7 |
| Groundnut | 22 to 32 | 27 | 28.5 | +1.5 | 27.8 | +0.8 |
| Pigeon pea | 18 to 38 | 28 | 27.3 | −0.7 | 24.0 | −4 |
| Soybean | 20 to 33 | 26.5 | 24.4 | −2.1 | 24.6 | −1.9 |
| Bambara groundnut | 19 to 30 | 24.5 | 27.6 | +3.1 | 24.3 | −0.2 |
| Sunflower | 17 to 34 | 25.5 | 24.7 | −0.8 | 22.5 | −3 |
| Cassava | 20 to 29 | 24.5 | 26.9 | +2.4 | 26.9 | +2.4 |
| Potato | 15 to 25 | 20 | 24.0 | +4 | 24.0 | +4 |
| Sweet potato | 18 to 28 | 23 | 25.8 | +2.8 | 25.8 | +2.8 |
| Yam | 25 to 32 | 28.5 | 26.6 | −1.9 | 26.6 | −1.9 |

| Measure | All stages | Window stages |
|---|---|---|
| Mean difference | +0.5 | −0.4 |
| Mean absolute difference | 2.1 | 2.6 |
| Profiles within 3 °C | 13 of 16 | 11 of 16 |
| Largest difference | 4.0 (potato) | 4.7 (rice indica) |

**What the comparison shows.**

1. **The sources agree on the centre and differ at the top.** The optimum midpoints differ by about 2 °C on average, with no consistent sign. The moderate thresholds differ by 4.5 °C on average, and the window is lower for 13 of 16 profiles.
2. **EcoCrop's optimum range is wide, so its upper end is high.** It is one range for the whole cycle: 15 °C wide for maize and 20 °C for pigeon pea. The stage ranges in the Concern report are 2.5 to 14 °C wide, with a median of 6.5 °C. The moderate tier starts at the upper end of the range, so a wider range gives a more lenient tier.
3. **The lowest-value rule adds to the gap.** The window takes the strictest of its stages. EcoCrop has one value for all of them.
4. **EcoCrop's absolute maximum is far above the temperatures that damage seed set in some crops.** For maize it is 47 °C, and the severe point made from it is 40 °C. Heating to 33 to 40 °C around silking cut kernel number by 52 to 75 % (Rattalino Edreira et al. 2011). A note in the Atlas code records that no maize area in Kenya has 14 days above 40 °C, so the EcoCrop severe tier gave no heat-exposed maize, in the historic period or under SSP5-8.5. It is not lenient for every crop: for pearl millet it is 40 °C, below the 42 °C at which seed set began to fall (Gupta et al. 2015).
5. **Rice.** EcoCrop's values for the species, 30 and 36 °C, bracket the 32 to 36.5 °C at which sterility begins (Satake and Yoshida 1978). The window's 26 to 30 °C lie below it. See open point 1.
6. **Potato.** EcoCrop's optimum of 15 to 25 °C has its midpoint at the 20 °C at which potato develops best (Rykaczewska 2015). The window's 27 and 37 °C, from one early stage, are higher. See open point 6.
7. **Common bean** is almost the same in both: 25 and 32 °C against 26 and 32.6 °C.

**What it does not show.** Which temperature the EcoCrop values refer to. The abstract read for this record does not say whether they are mean or maximum temperatures. The Atlas pipeline applied the same values to the season's mean temperature and to counts of days by daily maximum. From memory, and not checked for this record, the EcoCrop model is run on monthly mean temperatures. If that is right, the agreement of the midpoints suggests that the Concern report's optimum day values also behave like mean temperatures, and comparing them with daily maxima would overstate heat. This is an inference, not a finding. It bears on open point 3 of decision 0006.

**What follows.**

- The thresholds stay with the Concern table. EcoCrop has no stages, so it cannot support a heat window.
- Heat results from this pipeline will not be comparable with the Atlas results. The thresholds are lower for most crops, so more seasons and more area will be classed as exposed.
- EcoCrop is a candidate second source for the gaps in the Concern table: rice, potato, and a ceiling for sunflower (45 °C), cassava (35 °C) and sweet potato (38 °C). Not decided. Point 4 above is the caution: its absolute maximum is not a limit for seed set.

## Open

1. **Rice.** The window's thresholds (26, 28 and 30 °C) come from the grain-filling stage and lie below ordinary daily maxima in tropical lowland rice. Every season would be extreme, which is a constant and not a hazard. The report's ceiling at anthesis, 39 °C, is in turn above the 32 to 36.5 °C at which sterility begins (Satake and Yoshida 1978). The rice values need a second source, or the window needs to stop at anthesis (30 and 38 °C). The report takes its rice indica figure from Sánchez et al. (2014), whose values may be mean and not maximum temperatures. This also bears on open point 3 of decision 0006. EcoCrop's values for rice, 30 and 36 °C, are a candidate (see the comparison with EcoCrop).
2. **Starting the window earlier.** Sorghum, groundnut, common bean and cowpea are damaged in the 6 to 13 days before flowering. The report has no separate stage for that period in those crops. A fixed lead of about 10 days is the candidate.
3. **Placing the window in the season.** The stage durations give a range for the start day and for the length. Which day in the range the pipeline uses is not set. Midpoints are the starting proposal.
4. **The day rules.** The share for moderate, the count for extreme and the rule for severe, set on the Kenya cube with the other numbers left open by 0006.
5. **Whole-season crops under the lowest-value rule.** Cassava takes 27 °C from its root development stage, against 22 to 33 °C in the report's text. Yam takes 28 and 32.5 °C from vegetative growth, although tuber development tolerates 33 and 37 °C. A mean over stages gives about 30 °C for cassava and 31 °C for yam.
6. **Potato.** Three of its four stages are soil temperatures. The window uses one air-temperature stage, early vegetative growth, lasting 15 to 25 days. Tuber formation responds to soil and night temperature, which a daily maximum air temperature does not measure. EcoCrop gives 25 and 30 °C for the crop as a whole.
7. **No ceiling.** Sunflower, cassava and sweet potato have a moderate tier only. EcoCrop has an absolute maximum for each (45, 35 and 38 °C), with the caution given in the comparison.
8. **Crops without durations.** Rice indica, pigeon pea, cassava and sweet potato cannot be placed in the season from the report.

## Limits

- **Night temperature.** Cowpea is damaged by warm nights (Ahmed et al. 1992), and rising night temperatures are a growing threat across crops (Prasad et al. 2017). The pipeline has the daily maximum only.
- **Heat and drought.** Canopy temperature can be up to 7 °C above air temperature at 2 m, depending on soil moisture (Siebert et al. 2014), and water deficit increases temperature effects (Hatfield and Prueger 2015). The tiers treat heat and drought separately, so heat in a dry season is understated.
- **Ceilings are lethal limits.** Damage to seed set begins below them, as the rice and soybean experiments show. The severe band is where that damage sits.
- **Varieties differ.** The experiments above and the report give one value per crop. Tolerant and sensitive varieties of rice differ by 4.5 °C in the temperature that causes sterility (Satake and Yoshida 1978).

## Consequences

- The index cube needs **no `stage` dimension**. It holds one count per crop, tier and season, over one window.
- The window assignment is a judgement, not something the report shows. It lives in code (`REPRODUCTIVE_STAGES` and `WHOLE_SEASON` in `cc4a_hazards.crops`), not in the transcribed table. `heat_window` and `window_thresholds` compute the result.
- If the day rule per tier is adopted, tiers no longer nest by construction. A season can have five days above the ceiling without reaching the moderate share. The probability of "at least moderate" is the probability of reaching any tier.
- Thresholds off the half-degree grid remain (28.65, 29.3, 30.25, 31.3, 32.6 °C), so the temperature ladder question of 0006 stands.
- Per-stage thresholds remain available from `heat_thresholds` for checks and for later use.

## References

Each reference was looked up by DOI on Crossref on 21 Nov 2026 and the record matched. For all but one the abstract was read on the same day. The papers were not read in full, so each is cited only for what its abstract states. Ramirez-Villegas et al. (2013) was added, looked up and its abstract read on 22 Nov 2026.

- Ahmed FE, Hall AE, DeMason DA (1992). Heat injury during floral development in cowpea (*Vigna unguiculata*, Fabaceae). *American Journal of Botany* 79(7): 784-791. <https://doi.org/10.1002/j.1537-2197.1992.tb13655.x>
- Barnabás B, Jäger K, Fehér A (2008). The effect of drought and heat stress on reproductive processes in cereals. *Plant, Cell & Environment* 31(1): 11-38. <https://doi.org/10.1111/j.1365-3040.2007.01727.x>
- Concern Worldwide (2017). *Crop weather and climate vulnerability profiles*. Dublin: Concern Worldwide. See [crop temperature thresholds](../data/crop-temperature-thresholds.md).
- Deryng D, Conway D, Ramankutty N, Price J, Warren R (2014). Global crop yield response to extreme heat stress under multiple climate change futures. *Environmental Research Letters* 9(3): 034011. <https://doi.org/10.1088/1748-9326/9/3/034011>
- Djanaguiraman M, Prasad PVV, Boyle DL, Schapaugh WT (2013). Soybean pollen anatomy, viability and pod set under high temperature stress. *Journal of Agronomy and Crop Science* 199(3): 171-177. <https://doi.org/10.1111/jac.12005>
- El-Sharkawy MA (2004). Cassava biology and physiology. *Plant Molecular Biology* 56(4): 481-501. <https://doi.org/10.1007/s11103-005-2270-7>
- Eyshi Rezaei E, Webber H, Gaiser T, Naab J, Ewert F (2015). Heat stress in cereals: mechanisms and modelling. *European Journal of Agronomy* 64: 98-113. <https://doi.org/10.1016/j.eja.2014.10.003>
- FAO. *EcoCrop*, a database of the environmental requirements of plant species. Rome: Food and Agriculture Organization of the United Nations. Used as the copy in `metadata/ecocrop.csv` of the `hazards_prototype` repository, read on 22 Nov 2026. The date and version of that copy were not checked.
- Gourdji SM, Sibley AM, Lobell DB (2013). Global crop exposure to critical high temperatures in the reproductive period: historical trends and future projections. *Environmental Research Letters* 8(2): 024041. <https://doi.org/10.1088/1748-9326/8/2/024041>
- Gupta SK, Rai KN, Singh P, Ameta VL, Gupta SK, Jayalekha AK, Mahala RS, Pareek S, Swami ML, Verma YS (2015). Seed set variability under high temperatures during flowering period in pearl millet (*Pennisetum glaucum* L. (R.) Br.). *Field Crops Research* 171: 41-53. <https://doi.org/10.1016/j.fcr.2014.11.005>
- Hatfield JL, Prueger JH (2015). Temperature extremes: effect on plant growth and development. *Weather and Climate Extremes* 10: 4-10. <https://doi.org/10.1016/j.wace.2015.08.001>
- Jagadish SVK, Craufurd PQ, Wheeler TR (2007). High temperature stress and spikelet fertility in rice (*Oryza sativa* L.). *Journal of Experimental Botany* 58(7): 1627-1635. <https://doi.org/10.1093/jxb/erm003>
- Lizaso JI, Ruiz-Ramos M, Rodríguez L, Gabaldon-Leal C, Oliveira JA, Lorite IJ, Sánchez D, García E, Rodríguez A (2018). Impact of high temperatures in maize: phenology and yield components. *Field Crops Research* 216: 129-140. <https://doi.org/10.1016/j.fcr.2017.11.013>
- Lobell DB, Bänziger M, Magorokosho C, Vivek B (2011). Nonlinear heat effects on African maize as evidenced by historical yield trials. *Nature Climate Change* 1(1): 42-45. <https://doi.org/10.1038/nclimate1043> **Abstract not read:** the publisher's page could not be opened. The statement above is from memory of the paper and is to be checked against it before this record is used in a methods text.
- Porch TG, Jahn M (2001). Effects of high-temperature stress on microsporogenesis in heat-sensitive and heat-tolerant genotypes of *Phaseolus vulgaris*. *Plant, Cell & Environment* 24(7): 723-731. <https://doi.org/10.1046/j.1365-3040.2001.00716.x>
- Prasad PVV, Bheemanahalli R, Jagadish SVK (2017). Field crops and the fear of heat stress: opportunities, challenges and future directions. *Field Crops Research* 200: 114-121. <https://doi.org/10.1016/j.fcr.2016.09.024>
- Prasad PVV, Craufurd PQ, Summerfield RJ (1999). Sensitivity of peanut to timing of heat stress during reproductive development. *Crop Science* 39(5): 1352-1357. <https://doi.org/10.2135/cropsci1999.3951352x>
- Prasad PVV, Pisipati SR, Mutava RN, Tuinstra MR (2008). Sensitivity of grain sorghum to high temperature stress during reproductive development. *Crop Science* 48(5): 1911-1917. <https://doi.org/10.2135/cropsci2008.01.0036>
- Ramirez-Villegas J, Jarvis A, Läderach P (2013). Empirical approaches for assessing impacts of climate change on agriculture: the EcoCrop model and a case study with grain sorghum. *Agricultural and Forest Meteorology* 170: 67-78. <https://doi.org/10.1016/j.agrformet.2011.09.005>
- Rattalino Edreira JI, Budakli Carpici E, Sammarro D, Otegui ME (2011). Heat stress effects around flowering on kernel set of temperate and tropical maize hybrids. *Field Crops Research* 123(2): 62-73. <https://doi.org/10.1016/j.fcr.2011.04.015>
- Rykaczewska K (2015). The effect of high temperature occurring in subsequent stages of plant development on potato yield and tuber physiological defects. *American Journal of Potato Research* 92(3): 339-349. <https://doi.org/10.1007/s12230-015-9436-x>
- Sánchez B, Rasmussen A, Porter JR (2014). Temperatures and the growth and development of maize and rice: a review. *Global Change Biology* 20(2): 408-417. <https://doi.org/10.1111/gcb.12389>
- Satake T, Yoshida S (1978). High temperature-induced sterility in indica rices at flowering. *Japanese Journal of Crop Science* 47(1): 6-17. <https://doi.org/10.1626/jcs.47.6>
- Schlenker W, Roberts MJ (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *Proceedings of the National Academy of Sciences* 106(37): 15594-15598. <https://doi.org/10.1073/pnas.0906865106>
- Siebert S, Ewert F, Eyshi Rezaei E, Kage H, Graß R (2014). Impact of heat stress on crop yield: on the importance of considering canopy temperature. *Environmental Research Letters* 9(4): 044012. <https://doi.org/10.1088/1748-9326/9/4/044012>
- Teixeira EI, Fischer G, van Velthuizen H, Walter C, Ewert F (2013). Global hot-spots of heat stress on agricultural crops due to climate change. *Agricultural and Forest Meteorology* 170: 206-215. <https://doi.org/10.1016/j.agrformet.2011.09.002>
- Wheeler TR, Craufurd PQ, Ellis RH, Porter JR, Vara Prasad PV (2000). Temperature variability and the yield of annual crops. *Agriculture, Ecosystems & Environment* 82(1-3): 159-167. <https://doi.org/10.1016/S0167-8809(00)00224-3>
- Zinn KE, Tunc-Ozdemir M, Harper JF (2010). Temperature stress and plant sexual reproduction: uncovering the weakest links. *Journal of Experimental Botany* 61(7): 1959-1968. <https://doi.org/10.1093/jxb/erq053>
