# 0013 Cycle length for annual crops: method by crop group

**Status:** Accepted as a working default, 9 Dec 2026. Pete adopted the order below as the one the `calendar` stage starts from. Every method, number and threshold is **Pending expert review**, and any of them may be replaced by a later record. For cowpea, groundnut, soybean and rice the trial medians are taken by zone, not by country: Köppen–Geiger from 15 Dec 2026, the CC4A warmth bands since 16 Dec 2026 ([decision 0028](0028-cycle-length-zones.md)). Not built. It replaces the order of sources proposed in [decision 0011](0011-season-starts.md) ("Cycle length: proposed order of sources"). The cap of the Sahel's fixed lengths, 15 days after the end of the rains, is superseded by [decision 0021](0021-sahel-cap-45-days.md): 45 days. Rulings of 13 Dec 2026 (Pete, typed in the CC4A orchestrator session): the FAO Crop Calendar tool is used, under the CC BY 4.0 listing of FAO's catalogue ("Use as CC BY"); CAROB datasets under non-commercial licences stay in the trial medians and are listed in the [licence register](../data/licences.md) ("Keep, record"); sorghum and millet outside West Africa keep fixed days, and rice gets RiceAtlas ("3 - we should get hte atlas, otherwise endorse all"); the maize base is 8 °C ([decision 0023](0023-maize-classes-base-8.md)).

## Context

Decision 0004 sets a season window as the season start plus the crop's cycle length. Decision 0011 proposed one order of sources for that length: the Concern Worldwide (2017) stage durations summed, then trial norms, then the GGCMI phase 3 calendars, then 120 days.

Pete asked for a review of crop calendar publications for Africa before choosing. It was done in two passes and is in two research notes: [Crop calendars for sub-Saharan Africa](../research/crop-calendars-africa.md) and [Sowing dates and cycle length for annual crops](../research/sowing-and-cycle-length.md). The evidence and the numbers quoted here are in those notes. Three findings changed the order:

- **One length per crop does not fit.** Maize runs from about 90 days in the lowlands to 240 in the highlands. Most of that spread is temperature: Kenya's highland hybrid H614 takes 2.2 times the days of lowland early maize, but only about 1.25 times the thermal time.
- **GGCMI phase 3 keeps one season per cell.** In much of Kenya that is the short rains (Nakuru maize 89 days against 145 to 148 in the trials and the FAO Crop Calendar tool). In southern Africa its maize runs about 195 days, longer than the trials (139 to 179).
- **West African sorghum and millet landraces flower by day length.** In Mali a 30-day later sowing moved the flag-leaf date of photoperiod-sensitive sorghum by about 7 days (Sissoko et al. 2018). A fixed length from sowing puts their sensitive stages in the wrong weeks.

Perennial and multi-year crops are covered by [decision 0012](0012-perennial-windows.md).

## Decision

**1. Stage shares come from Concern Worldwide (2017).** Its stage durations, scaled to the total length, place the heat windows of decision 0007. A crop without Concern stages has one stage for the whole season.

**2. Total length runs from sowing to physiological maturity, and the method depends on the crop group:**

| Crop group | Method | Sources, in order |
|---|---|---|
| Maize, common bean, wheat, potato, highland sorghum | Thermal time to maturity per maturity class, turned into fixed days per cell from the climatological daily mean temperature | Class values from the literature, calibrated so that the days match the country trial medians where those exist |
| Lowland legumes and oilseeds (cowpea, groundnut, soybean, sesame, pigeon pea, bambara groundnut), sweet potato, yam | Fixed days by country | Pooled ERA and CAROB trial median where the crop has at least 10 season-sites in the country, less the harvest gap; the FAO Crop Calendar tool's country median; GEOGLAM planting to ripening; the sub-Saharan median of dataset medians |
| Sorghum and millet landraces in the Sudan and northern Guinea savannas of West Africa | Photoperiod rule: flowering about 10 days before the mean end of the rains, maturity 30 to 35 days later, with at least 60 days after sowing | The climatological cessation of the `onset` stage |
| Sorghum and millet in the Sahel proper | Fixed days, 85 to 100, capped near the mean end of the rains plus 15 days | As above |
| Rice | Cycle length by unit and season, less seedling age | RiceAtlas; until it is downloaded, the fixed-days route |
| Any other annual crop | Fixed days by country | The fixed-days route |

Where none of these gives a length: the Concern (2017) durations summed, then 120 days, flagged `cycle_default`.

**3. GGCMI phase 3, the FAO tool and GEOGLAM are checks.** A cell is flagged where its length differs from the trial median by more than 60 %.

**4. A window ends at physiological maturity.** Where a source gives harvest, a gap is subtracted: maize about 21 days, sorghum and groundnut 7 to 14, soybean 14 to 21, other legumes about 7.

**Rules that go with the order:**

- A trial found in both ERA and CAROB is counted once.
- Lengths are fixed per cell from the climate normal. Thermal time year by year is a sensitivity run.
- The daily mean temperature comes from CHIRTS-ERA5, the pipeline's only temperature source, after the level correction of decision 0010.
- The FAO Crop Calendar tool is held until CC4A rules on its licence. Until then the fixed-days route passes from the trial median to GEOGLAM. (Ruled 13 Dec 2026: used as CC BY 4.0; see Not decided, item 5.)

## Why

- **It follows what drives the length.** Temperature for the crops grown across a wide range of altitude, day length for the West African landraces, and little of either for lowland legumes, where fixed days are enough.
- **It keeps Concern where Concern is strong.** The table gives stages, and the heat windows of decision 0007 need them. Its totals are rough sums of stages and cannot vary by place.
- **The trials and the FAO tool agree where both cover a country** (Kenya maize 145 and 148 days), so the country medians are a fair anchor for the thermal-time classes.
- **Yield is fixed at physiological maturity.** Trials and most calendars record harvest, 7 to 35 days later.

## Consequences

- **The `calendar` stage needs new inputs:** a climatological daily mean temperature per cell; a maturity class per crop and place; the country table of trial medians; and a mask of the Sudan and northern Guinea savannas and of the Sahel.
- **Temperature error passes into length.** A 1.45 °C error in the daily mean shortens highland maize by about 25 days, so the lengths in the Kenyan highlands depend on the correction of decision 0010.
- **Expect two to four weeks of error** against observed calendars, whatever the method.
- **Decision 0011** keeps its season starts. Its order of cycle-length sources is replaced by this record.

## Not decided

1. The base temperature for maize thermal time (8 or 10 °C), and the class values for bean, wheat, potato and highland sorghum. Base settled 13 Dec 2026: 8 °C ([decision 0023](0023-maize-classes-base-8.md)). Bean and sorghum: "Keep fixed, search" (decision 0018, item 4).
2. Which maturity class is grown where. No survey gives early against late maize area by country or altitude.
3. Where the photoperiod rule applies: the limits of the savanna zones, and the area under insensitive improved varieties (20 to 40 % in Mali, Nigeria and Senegal).
4. Sorghum and millet outside West Africa and the highlands (the East African lowlands, southern Africa). They follow the fixed-days route until a rule is chosen. Endorsed as a working default, 13 Dec 2026.
5. The licence of the FAO Crop Calendar tool, and whether CAROB datasets under non-commercial licences stay in the trial medians. Settled 13 Dec 2026: the tool is used as CC BY 4.0, the licence of one of its two catalogue listings ("Use as CC BY"), so the fixed-days route goes from the trial median to the tool, then GEOGLAM, once the country table is built; the CAROB NC datasets stay and are listed in the licence register ("Keep, record").
6. Whether the window sits at each year's onset or at the mean onset (decision 0011, item 2). The research notes recommend the mean onset for the window and the year's onset for drought.
7. Manual downloads still needed: RiceAtlas, and the Global Yield Gap Atlas station runs that would give calibrated thermal time. RiceAtlas requested by Pete, 13 Dec 2026; the download waits for his own go.

## References

DOIs were checked on Crossref (DataCite for datasets) on 8 Dec 2026 by the research sessions; "Read" is what those sessions read. The research notes give the full lists. The works this record rests on:

- Becker-Reshef I, Barker B, Mobley K and others (2025). GEOGLAM Crop Monitor Sub-National Crop Calendars v1.3. Zenodo. <https://doi.org/10.5281/zenodo.15850408> Read: readme; attribute table analysed.
- CAROB, standardised agricultural research data: <https://github.com/reagro/carob>; CC-licensed bundle of November 2026. No DOI; each dataset carries its own licence and citation. Read: metadata and data files.
- Diancoumba M, Kholová J, Adam M, Famanta M and others (2024). APSIM-based modeling approach to understand sorghum production environments in Mali. *Agronomy for Sustainable Development* 44: 25. <https://doi.org/10.1007/s13593-023-00909-5> Read: full text.
- Elliott J, Müller C, Deryng D, Chryssanthacopoulos J and others (2015). The Global Gridded Crop Model Intercomparison: data and modeling protocols for Phase 1. *Geoscientific Model Development* 8: 261-277. <https://doi.org/10.5194/gmd-8-261-2015> Read: full text. Source of the harvest gaps.
- ERA 2026.1 trial norms, derived by the CC4A evidence work: see [decision 0011](0011-season-starts.md). ERA values: Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](../data/licences.md).
- FAO Crop Calendar tool, <https://cropcalendar.apps.fao.org/>. Web resource, no DOI; licence not settled. Read: API records for 35 countries.
- Haussmann BIG, Rattunde HF, Weltzien-Rattunde E, Traoré PSC and others (2012). Breeding strategies for adaptation of pearl millet and sorghum to climate variability and change in West Africa. *Journal of Agronomy and Crop Science* 198: 327-339. <https://doi.org/10.1111/j.1439-037x.2012.00526.x> Read: full text.
- Jägermeyr J, Müller C, Minoli S, Ray D, Siebert S (2021). GGCMI Phase 3 crop calendar (v1.01). Zenodo. <https://doi.org/10.5281/zenodo.5062513> Read: record; rain-fed files analysed.
- Kassam AH and others (1991). *Agro-ecological land resources assessment for agricultural development planning: a case study of Kenya*. World Soil Resources Report 71/4. FAO. No DOI. Read: Table A4.1.
- Kipkulei HK, Bellingrath-Kimura SD, Lana M, Ghazaryan G and others (2022). Assessment of maize yield response to agricultural management strategies using the DSSAT–CERES-Maize model in Trans Nzoia County in Kenya. *International Journal of Plant Production* 16: 557-577. <https://doi.org/10.1007/s42106-022-00220-5> Read: full text.
- Laborte AG, Gutierrez MA, Balanza JG, Saito K and others (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4: 170074. <https://doi.org/10.1038/sdata.2017.74> Read: full text. Data not downloaded.
- Sissoko S and others (2018). Combined agronomic and climatic approaches for sorghum adaptation in Mali. *African Journal of Agricultural Research* 13: 1816-1827. <https://doi.org/10.5897/AJAR2018.13274> Read: full text.
- van Bussel LGJ, Stehfest E, Siebert S, Müller C and others (2015). Simulation of the phenological development of wheat and maize at the global scale. *Global Ecology and Biogeography* 24: 1018-1029. <https://doi.org/10.1111/geb.12351> Read: abstract only. Source of the expected error.
- Concern Worldwide (2017): see [decision 0006](0006-heat-tiers.md). Dunning et al. (2016): see [decision 0011](0011-season-starts.md).
