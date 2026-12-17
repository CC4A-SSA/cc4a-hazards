# Crop calendars for sub-Saharan Africa: sources and season windows

**Status:** Research note, 6 Dec 2026; corrected 8 Dec 2026 after a second pass ([sowing and cycle length](sowing-and-cycle-length.md)). Literature and datasets only; no pipeline code. Pending expert review. It informs the `calendar` stage and the cycle-length order proposed in [decision 0011](../decisions/0011-season-starts.md); it decides nothing.

## Summary

- **Most calendars for Africa share one root.** GGCMI phase 3, SAGE, MIRCA2000 and the JRC calendars all trace back, for most African countries, to national FAO and USDA calendars compiled before 2010. They are not independent checks of each other.
- **GGCMI phase 3 should not set cycle length.** Its bean, groundnut, pea, sunflower and potato lengths come mostly from MIRCA2000 month ranges and are close to 150 days everywhere. Its maize, sorghum and millet come mostly from the JRC calendars, but it keeps one season per cell: in much of Kenya that is the short rains (crop-weighted Kenya maize 89 days, against 145 to 148 in trials and the FAO tool), and in southern Africa its maize runs about 195 days, longer than trials and the FAO tool. It stays a check.
- **The FAO Crop Calendar tool is the most recent and most Africa-specific source.** It gives sowing and harvest windows and a growing period in days per agro-ecological zone, for 35 sub-Saharan countries and many minor crops. Zones have names, not shapes. The tool states no licence, and two FAO catalogue records give different ones (CC BY 4.0 and CC BY-NC-SA 4.0); its numbers here are for review until CC4A rules on FAO terms. Where it and the trials cover the same country they mostly agree (Kenya maize 148 and 145 days).
- **Perennials have no planting date to anchor on.** No calendar product gives a hazard window for coffee, cocoa or tea. Impact studies use a crop year, the dry season, or a phenophase window set per country.
- **Recommendation (revised 8 Dec):** split the question in two. Concern (2017) gives the shares of each stage within the season; the total length comes from thermal time for maize, bean, wheat, potato and highland sorghum, from a photoperiod rule for West African sorghum and millet landraces, and from fixed days by country (trials, then the FAO tool, then GEOGLAM) for lowland legumes. Then Concern sums, then a flagged default. Windows end at physiological maturity, not harvest.

## Sources

| Source | Crops | Resolution | Gives | Seasons | Years | Built from | Licence | Where |
|---|---|---|---|---|---|---|---|---|
| GGCMI phase 3 (Jägermeyr et al. 2021) | 18: barley, bean, cassava, cotton, maize, millet, groundnut, pea, potato, rapeseed, rice (2 seasons), rye, sugar beet, sugarcane, sorghum, soybean, sunflower, wheat (spring, winter) | 0.5°, all land (gap-filled) | Planting day, maturity day, season length, source used | 1 (rice 2; wheat spring and winter) | Static, multi-year average | Composite: national products first; in Africa the JRC calendars (Dimou et al. 2018), else the median of SAGE, MIRCA2000 and Iizumi et al. (2019). Maturity is harvest less a crop-specific gap. Sugarcane capped at 365 days | CC BY 4.0 | [Zenodo 5062513](https://doi.org/10.5281/zenodo.5062513); yearly versions for 15 crops on ISIMIP |
| SAGE (Sacks et al. 2010) | 19: barley, cassava, cotton, groundnut, maize, millet, oats, potato, pulses, rapeseed, rice, rye, sorghum, soybean, sugar beet, sunflower, sweet potato, wheat, yam | 5′ and 0.5° | Planting and harvest dates (start, end, middle) | 1, with second seasons for some crops | Around 2000 | Digitised national and sub-national calendars from six sources (FAO, USDA and others) | No licence stated; the page asks users to write to say how they use it | [SAGE crop calendar page](https://sage.nelson.wisc.edu/data-and-models/datasets/crop-calendar-dataset/) |
| MIRCA2000 (Portmann et al. 2010) | 26 classes, including cassava, sugarcane, oil palm, pulses, citrus, cocoa, coffee, other perennials, other annuals | 5′; calendars for 402 spatial units | Monthly growing area; start and end month per sub-crop | Several sub-crops per unit (multiple cropping) | 1998–2002 | National and sub-national statistics and calendars | CC BY 4.0 (Zenodo record) | [Zenodo 7422506](https://doi.org/10.5281/zenodo.7422506) |
| MIRCA-OS (Kebede et al. 2025) | 23 classes, including cassava, cocoa, coffee, oil palm, sugarcane, pulses; banana and tea sit in "others perennial" | 5′ (and 0.5°); calendars per spatial unit | Monthly growing area; planting and maturity months | As MIRCA2000 | 2000, 2005, 2010, 2015 | Calendars taken from GGCMI phase 3 (14 crops), RiceAtlas (rice) and MIRCA2000 (groundnut, pulses, other annuals). Cocoa, coffee, oil palm and sugarcane treated as perennial | Data CC BY 4.0 (HydroShare); article CC BY-NC-ND 4.0 | [HydroShare](https://doi.org/10.4211/hs.60a890eb841c460192c03bb590687145) |
| JRC ASAP calendars (Dimou et al. 2018) and phenology | Main crops of 80 food-insecure countries | National and first sub-national level; phenology per pixel | Sowing and harvest per crop and unit; start and end of greenness | 1 or 2 | Calendars from FAO (2005), USDA (1994), IRRI; phenology 2003–2016 | National calendars matched to satellite phenology and downscaled with statistics | Reuse authorised with acknowledgement (European Commission policy) | [ASAP download page](https://agricultural-production-hotspots.ec.europa.eu/files/) |
| Iizumi et al. (2019), "GSHW" | Maize, rice, wheat (spring, winter), soybean | 0.5° | Daily probability of sowing and harvest; three variety lengths | Multiple cropping modelled | Weather 1996–2005 | Rule-based model: heat, chilling, moisture, field workability | Article CC BY-NC-ND 4.0; data licence not checked | Article |
| SACRA (Kotsuki and Tanaka 2015) | Wheat (2 types), maize, rice, soybean, cotton | 5′ | Sowing and harvest dates | 1 dominant crop per cell | NDVI 2004–2006 | Satellite NDVI | Article CC BY 3.0; data licence not checked | Article |
| WorldCereal (Franch et al. 2022) | Maize, wheat | 0.5° | Start and end of season | First maize season and winter wheat in the archived files | Recent | Random forest trained on Crop Monitor, USDA, FAO and ASAP calendars | CC BY-SA 4.0 | [PANGAEA 946550](https://doi.org/10.1594/PANGAEA.946550) |
| GEOGLAM Crop Monitor calendars, v1.3 | Maize, millet, sorghum, rice, beans, teff, wheat, soybean | First sub-national level (FAO GAUL 1), grouped by agro-ecological zone | Five stages, in half-month steps: planting to early vegetative, vegetative to reproductive, ripening to harvest, end of harvest, out of season | Numbered by production share | Current practice | GIEWS, FEWS NET, national ministries and country partners | CC BY 4.0 | [Zenodo 15850408](https://doi.org/10.5281/zenodo.15850408) |
| FAO Crop Calendar tool | Over 130 crops; in sub-Saharan Africa includes cassava, banana, coffee (5 countries), yam, taro, cocoyam, sweet potato, pulses, sesame, teff, fonio, sugarcane, vegetables. No tea; cocoa in 1 country | Agro-ecological zone within country | Early and late sowing, early and late harvest, growing period in days (a range), "all year" flag | 1 to 3 per zone | Records updated 2020–2025 | National experts, compiled by FAO | Not stated on the tool; FAO general terms apply | [Tool](https://cropcalendar.apps.fao.org/); public JSON API |
| FAO GIEWS country briefs | Main staples per country | Country | A calendar graphic and prose | 1–3 | Current | FAO analysts | CC BY 4.0 | [GIEWS country briefs](https://www.fao.org/giews/countrybrief/) |
| FEWS NET seasonal calendars | Main staples and income sources | Country or livelihood zone | Monthly graphic of planting, harvest, lean season | 1–3 | Current | FEWS NET analysts | Not checked; data explorer needs a free account | [FEWS NET](https://fews.net/) |

Two related products give no calendar of their own: Waha et al. (2012) simulate sowing dates for 11 annual crops from climate and test them against MIRCA2000; Waha et al. (2020) map multiple cropping systems from MIRCA2000. Waha et al. (2013) models sowing dates and sequential cropping systems in sub-Saharan Africa as an adaptation option, from a survey of 8,697 households in 10 countries.

### What the sources say in practice

**GGCMI phase 3 over sub-Saharan Africa**, rain-fed files, all land cells from 35° S to 18° N and 18° W to 52° E. Cells are not weighted by crop area and include gap-filled cells.

| Crop | Season length, days: P10 / median / P90 | Kenya: P10 / median / P90 | Main source of the cells |
|---|---|---|---|
| Maize | 84 / 119 / 224 | 79 / 99 / 244 | JRC 81 %, MIRCA 9 %, SAGE 7 % |
| Sorghum | 122 / 152 / 230 | 100 / 140 / 220 | JRC 71 %, SAGE 17 %, MIRCA 12 % |
| Millet | 115 / 152 / 230 | 100 / 120 / 152 | JRC 59 %, SAGE 23 %, MIRCA 18 % |
| Rice, season 1 | 100 / 144 / 212 | 120 / 170 / 221 | RiceAtlas 100 % |
| Soybean | 101 / 131 / 161 | 86 / 129 / 184 | SAGE 42 %, MIRCA 33 %, Iizumi 25 % |
| Bean | 150 / 150 / 152 | 130 / 152 / 160 | MIRCA 88 % |
| Groundnut | 136 / 150 / 152 | 150 / 152 / 152 | MIRCA 79 % |
| Potato | 125 / 150 / 180 | 152 / 152 / 152 | MIRCA 78 % |
| Cassava | 130 / 244 / 244 | 244 / 244 / 244 | MIRCA 82 % |
| Sugarcane | 364 / 364 / 364 | 364 / 364 / 364 | MIRCA 100 % (capped) |

The 150-day and 244-day values are whole months (five and eight) from MIRCA2000. For legumes and roots GGCMI phase 3 adds a plausible-looking number with no local information in it.

**FAO Crop Calendar tool**, all records for the 35 sub-Saharan countries with data (Lesotho returned none). Each zone gives a range; the table uses the median of range midpoints across zones and seasons.

| Crop | Countries | Median growing period, days | Note |
|---|---|---|---|
| Maize | 34 | 105 (range 55–245) | Codes 0113 ("Corn, sweet" in the English API, but grain maize) and 0338 ("Corn", 2025 updates); Kenya's upper highlands 210–280 |
| Sorghum | 28 | 110 | |
| Rice | 27 | 125 | |
| Cowpea | 28 | 82.5 | |
| Groundnut | 33 | 105 | |
| Common bean | 26 | 87.5 | Code 0027 ("Bean, broad green") and the 2025 records of 0026. Before 2025, code 0026 ("Bean") is proso millet in Kenya and Sudan |
| Soybean | 20 | 112.5 | |
| Pigeon pea | 9 | 150 | |
| Bambara groundnut | 7 | 140 | |
| Sweet potato | 29 | 120 | |
| Potato | 27 | 105 | |
| Yam | 13 | 210 | |
| Taro / cocoyam | 12 / 7 | 225 / 245 | |
| Sesame | 20 | 115 | |
| Cassava | 30 | 285 (range 12–570) | Mostly "all year"; some values look like months |
| Sugarcane | 22 | 405 | Mostly "all year" |
| Banana | 21 | 317.5 | Mostly "all year"; mixed units |
| Coffee | 5 | none | "All year" only |

Rerun (writes nothing to the repository; the API needs no key):

```bash
for c in BI CV CM TD CI DJ GQ ER SZ ET GA GH GN GW KE LS LR MG MW ML MR MU MZ NA NE RW ST SN SL SO SD TG UG TZ ZM ZW; do
  curl -s "https://api-cropcalendar.apps.fao.org/api/v1/countries/$c/cropCalendar?language=en" -o "$c.json"
done
```

Then, per crop name, take each session's `growing_period.value` where `growing_period.period` is `days`, the midpoint of its range, and the median over all sessions. The GGCMI table is the 10th, 50th and 90th percentile of `growing_season_length` over the box above, with `data_source_used` counted per cell.

**Against what we have.** Concern ranges are rough sums of stage durations (decision 0011). ERA norms are medians of sub-Saharan trials with well-dated planting and harvest (Stream A3, internal).

| Crop | Concern 2017 | ERA trials | CAROB trials | FAO tool | GGCMI3, SSA median |
|---|---|---|---|---|---|
| Maize | 115–165 | 134 | 143 (22 datasets) | 105 | 119 |
| Common bean | 95–120 | 101 | 106 (12) | 87.5 | 150 (MIRCA months) |
| Cowpea | 80–100 | 73 | 77 (52) | 82.5 | not covered |
| Yam | 105–125 | 222 (5 trials) | 192 (1 dataset, 6 sites) | 210 | not covered |
| Sorghum | not summed here | no norm known here | 123 (37) | 110 | 152 |
| Groundnut | not summed here | no norm known here | 120 (7) | 105 | 150 (MIRCA months) |
| Soybean | not summed here | no norm known here | 120 (16) | 112.5 | 131 |
| Rice | not summed here | no norm known here | 136 (5) | 125 | 144 |
| Cassava | none | 365 (all ERA seasons) | 365 (1,181) | 285 | 244 (MIRCA months) |

ERA values: Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](../data/licences.md).

Yam is the clearest case: the FAO tool, the ERA trials and CAROB agree on six to seven months, and Concern's 105–125 days looks like a stage subtotal, not a full cycle. GGCMI's 150 days for bean and groundnut is too long. Trial medians for maize (134 to 143 days) are longer than FAO's 105 because they come from different countries: FAO's median is pulled down by lowland West and Central Africa, where trials are few, while most CAROB maize is from Rwanda. Country by country they mostly agree (Kenya 148 and 145); the rest is harvest against maturity and station altitude. See the country table in [sowing and cycle length](sowing-and-cycle-length.md). Pending expert review.

### CAROB trials

CAROB compiles agronomic trials and surveys into one standard table (variable names, units, dates). The release used here is the November 2026 CC-licensed bundle (`carob_all_202611-cc.zip`, SHA-256 `142711e9…a39bec7`), which holds only datasets under a Creative Commons licence. Each dataset keeps its own licence in the metadata. Numbers below use licences that CC4A counts as open (CC BY, BY-SA, BY-NC, BY-NC-SA, CC0, Etalab): 2,487 datasets with sub-Saharan rows, 2,228 of them published by IITA (mostly cassava trials); 207 rows under ND licences are left out. (The 6 Dec version also left out NC datasets; adding them moved the medians by 2 days at most, except pigeon pea, which went from 1 to 10 season-sites.)

**Method.** Rows in sub-Saharan countries where both `planting_date` and `harvest_date` are full dates. One value per season-site: dataset, country, location, site, crop, planting and harvest date. Rain-fed only. Lengths under 30 days are dropped as errors; over 400 days are kept apart as perennial, ratoon or date error. The survey group (farmer-reported dates) is kept apart from trials. `maturity_days` (days to physiological maturity, reported in variety trials) is summarised separately, as the median per dataset, location and crop.

| Crop | Season-sites | Datasets | Countries | Planting to harvest, days: P10 / median / P90 | Median of dataset medians | Days to maturity, median (datasets) | Over 400 days |
|---|---|---|---|---|---|---|---|
| Maize | 3,230 | 22 | 8 | 119 / 143 / 181 | 147 | 103 (8) | 0 |
| Cassava | 1,958 | 1,181 | 8 | 274 / 365 / 388 | 365 | | 296 |
| Cowpea | 2,059 | 52 | 16 | 55 / 77 / 108 | 180 (see below) | | 24 |
| Groundnut | 1,803 | 7 | 6 | 87 / 120 / 162 | 115 | 109 (5) | 2 |
| Soybean | 1,031 | 16 | 15 | 100 / 120 / 150 | 118 | 109 (13) | 9 |
| Common bean | 458 | 12 | 5 | 84 / 106 / 133 | 108 | 79 (5) | 3 |
| Sorghum | 293 | 37 | 7 | 97 / 123 / 186 | 143 | 110 (48) | 0 |
| Wheat | 112 | 3 | 2 | 111 / 129 / 162 | 128 | | 1 |
| Rice | 91 | 5 | 4 | 119 / 136 / 168 | 127 | 114 (3) | 0 |
| Sweet potato | 28 | 3 | 2 | 119 / 144 / 242 | 224 | | 0 |
| Small millets | 24 | 1 | 1 (Malawi) | 188 / 198 / 212 | | 132 (2, finger millet) | 0 |
| Potato | 22 | 9 | 5 | 104 / 118 / 131 | 114 | | 0 |
| Pigeon pea | 10 | 2 | 1 (Zimbabwe) | 130 / 152 / 155 | 137 | | 0 |
| Yam | 6 | 1 | 1 | 166 / 192 / 218 | | | 0 |

By country, where a crop has at least 10 season-sites: maize runs from 105 days in Nigeria to 139 in Zimbabwe, 143 in Rwanda, 179 in Malawi and 199 in Ethiopia; sorghum from 109 (Nigeria) and 120 (Mali) to 190 (Malawi); soybean from 102 (Senegal) to 154 (Zimbabwe); common bean from 98 (Rwanda) to 127 (Uganda); sweet potato 126 in Ghana and 224 in Uganda. Cassava trials sit at 334 to 366 days in every country, the 12-month harvest of variety trials, not farm practice. Farmer-reported survey dates give longer seasons than trials for maize (median 155 days, 7,710 records) and sorghum (154).

**Cautions.**

- **A few datasets dominate.** One Nigerian dataset gives 1,796 of the 2,059 cowpea season-sites, Rwanda 2,874 of 3,230 maize, Tanzania 1,607 of 1,803 groundnut. The median of dataset medians is the fairer summary where they differ. For cowpea it is 180 days because 34 single-site IITA datasets report 160 to 260 days, which looks like date errors or seed plots; the season-site median (76) is the plausible one.
- **Harvest is not maturity.** Where both exist, days to maturity are 10 to 40 days shorter than planting to harvest (maize 103 against 144, bean 79 against 106). GGCMI phase 3 reports maturity; ERA and CAROB report harvest.
- **Nothing for the perennials.** In open sub-Saharan datasets CAROB has rows for coffee (11 datasets), cocoa (4), tea (5), banana (16), plantain, sugarcane (11), taro, sesame, pearl millet (12) and bambara groundnut (12), but no harvest date to the day for any of them.

**Overlap with ERA.** Small. The ERA × Carob audit (a separate project) matched 21 CAROB datasets to 14 ERA studies by publication DOI. Among the season-sites above, those datasets give 102 of 293 sorghum, 49 of 91 rice, 63 of 3,230 maize, 44 of 2,059 cowpea, 24 of 458 bean and 21 of 1,031 soybean; none of the groundnut, cassava or sweet potato. Most CAROB data are released trial datasets, above all IITA's, that ERA, built from publications, does not hold. Matching was by DOI only, not trial by trial, so some overlap may be missed. Pooling should count a matched trial once.

Rerun (CC-licensed bundle; no account needed):

```bash
curl -sLO https://geodata.ucdavis.edu/carob/carob_all_202611-cc.zip
unzip -q carob_all_202611-cc.zip -d carob
```

Then, in Python with pandas: read every `carob_*_latest-cc.csv` except `weather` and `soil_samples`, keeping `dataset_id, country, location, site, crop, planting_date, harvest_date, maturity_days, irrigated`; join `license` from the matching `*_metadata-cc.csv`; drop licences containing ND; keep sub-Saharan countries and full dates (`YYYY-MM-DD`); compute harvest minus planting in days; drop duplicates on dataset, country, location, site, crop, planting date, harvest date and irrigation; set aside the `survey` group, irrigated rows, lengths under 30 days and over 400 days; then take quantiles per crop, per crop and country, and per crop over dataset medians.

## Coverage of the CC4A crops

The evidence repository's `data/commodities.csv` lists 49 crop rows (coffee appears as coffee, arabica coffee and robusta coffee). Key: **y** gives a length or dates for the crop; **g** only as part of a group (for example "pulses" or "millet"); **a** only an "all year" flag, no length; blank, not covered. ERA: **y** where the norm is known to this note; 12 crops had a norm on 3 Dec 2026, the rest are not listed here.

| CC4A crop | Concern | ERA | GGCMI3 | SAGE | MIRCA2000 | FAO tool | GEOGLAM |
|---|---|---|---|---|---|---|---|
| maize | y | y | y | y | y | y | y |
| sorghum | y | | y | y | y | y | y |
| pearl_millet | y | | g | g | g | y | g |
| small_millet | | | g | g | g | y | g |
| wheat | | | y | y | y | y | y |
| barley | | | y | y | y | y | |
| rice | y | | y | y | y | y | y |
| other_cereals (teff, fonio) | | | | | | y | y (teff) |
| common_bean | y | y | y | g | g | y | y |
| cowpea | y | y | | g | g | y | |
| groundnut | y | | y | y | y | y | |
| soybean | y | | y | y | y | y | y |
| pigeon_pea | no durations | | | g | g | y | |
| bambara_groundnut | y | | | g | g | y | |
| chickpea | | | | g | g | y | |
| lentil | | | | g | g | y | |
| other_pulses | | | g (pea) | g | g | y | |
| cassava | no durations | | y (8 months, MIRCA) | y | y | y / a | |
| potato | y | | y | y | y | y | |
| sweet_potato | no durations | | | y | | y | |
| yam | y | y | | y | | y | |
| taro | | | | | | y | |
| other_roots | | | | | | y (cocoyam) | |
| sesame | | | | | | y | |
| sunflower | y | | y | y | y | y | |
| rapeseed | | | y | y | y | y | |
| other_oil_crops | | | | | | y (castor, niger seed) | |
| sugarcane | | | y (capped 365) | | y | y / a | |
| sugar_beet | | | y | y | y | y | |
| cotton | | | y | y | y | y | |
| other_fibre_crops | | | | | | y (jute) | |
| tobacco | | | | | | y | |
| onion | | | | | | y | |
| tomato | | | | | | y | |
| vegetables | | | | | | y | |
| banana | | | | | g (other perennial) | a | |
| plantain | | | | | g | a (1 country) | |
| coffee, coffee_arabica, coffee_robusta | | | | | a | a (5 countries) | |
| cocoa | | | | | a | a (1 country) | |
| tea | | | | | g | | |
| oil_palm | | | | | a | a | |
| coconut | | | | | g | a | |
| rubber | | | | | g | | |
| citrus | | | | | a | y (mixed units) | |
| tropical_fruit | | | | | g | a (mango, pineapple, papaya) | |
| temperate_fruit | | | | | g | | |
| rest_of_crops | | | | | g (other annual) | | |

MIRCA-OS follows GGCMI3 and MIRCA2000 crop by crop. Iizumi, SACRA and WorldCereal cover only maize, wheat, rice, soybean (and cotton in SACRA).

## Perennials and multi-year crops

No calendar product gives a hazard window for these crops. MIRCA2000 and the FAO tool record coffee, cocoa, oil palm and most fruit as growing all year, which says when the crop is in the field, not when it is sensitive. What impact studies use:

**Coffee.** Flowering follows the first good rain after a dry spell of two to four months; heat at flowering can abort flowers (DaMatta and Ramalho 2006). The Brazilian phase scheme runs over two years: flowering and fruit expansion, then bean filling, then ripening (Camargo and Camargo 2001); its months must be shifted for East Africa, where bimodal rains give two flowerings. Empirical studies differ. Craparo et al. (2015) relate Tanzanian arabica yields to minimum temperature over a 1961–2012 annual series (abstract read); warm nights over the ripening period bring harvest forward (Craparo et al. 2021, abstract read). Kath et al. (2022) use vapour pressure deficit over the flowering and fruit development season set per country, with a threshold near 0.82 kPa (abstract read; country months not seen). Kath et al. (2020) use growing-season temperature for robusta (Asia; abstract read); Lwiza and Barkley (2025) find robusta yields in Uganda fall above about 28 °C (abstract read; window not stated).

**Cocoa.** Pods take five to six months from pollination, with rapid growth between weeks 8 and 18; rain in the first four months of pod growth matters most, and more than three months below 100 mm is damaging (Lahive et al. 2019). In Ghana, on-farm yields follow radiation and conditions in the main dry season (December to February) of the current and previous year, chosen by model fit over four seasons in a March-to-February crop year (Asante et al. 2021). A crop model for Côte d'Ivoire, Ghana, Nigeria and Cameroon finds dry-season rainfall the strongest driver (Asante et al. 2025). Suitability models use whole-year and quarterly variables (Läderach et al. 2013); a productivity model counts consecutive months below 100 mm (Black et al. 2021). Drought killed many shaded trees in Ghana in 2015–16 (Abdulai et al. 2018, abstract read).

**Tea.** Plucking is continuous; shoot growth slows below about 13 °C and above about 30 °C, and the shoot cycle lengthens in the cool dry season (De Costa et al. 2007). In Kenya the best single window, chosen from all runs of consecutive months, is January to April, the dry season (Rigden et al. 2020). Weekly yields lag the weather by one to two weeks and are lowest in the cold season, June to August (Rwigi and Oteng'i 2009). Monthly regressions in Nandi use current and previous-year months (Sitienei et al. 2017, abstract read). No peer-reviewed yield–climate study for Malawi tea was found.

**Banana and plantain.** Mats fruit all year; a bunch takes over a year from sucker to flowering and three to four months to fill. In Uganda, rainfall over the 12 months before harvest was the most consistent predictor of bunch weight, and rain in the 6 months before flowering set finger number; bunches were 8–28 % lighter in dry periods (van Asten et al. 2011, read as a thesis chapter). Bunch size may be fixed at floral initiation, and production is very sensitive to dry soil (Turner et al. 2007). The global study uses calendar-year mean temperature and annual rainfall with no phenology, and finds an optimum near 30 °C for Africa (Varma and Bebber 2019).

**Cassava.** Planted at the rains and harvested from 8 to over 18 months, often piece by piece. Drought in the first five months after planting, during root initiation and early bulking, cuts yield most, by up to 60 % (Okogbenin et al. 2013, citing a staggered-drought trial). MIRCA2000 models an 8-month and a 21-month variety and assumes half of rain-fed cassava is the long one (Portmann et al. 2010). Weather explains little of national cassava yields because the growing season and production year are poorly defined (Schlenker and Lobell 2010). Suitability studies use EcoCrop season lengths (Jarvis et al. 2012, abstract read), which this project has set aside.

**Sugarcane.** Harvested at 12 to 14 months in the tropics and 12 to 24 months in the subtropics, then regrown as ratoons; water matters most at establishment and during stalk growth, and a dry-off before harvest raises sugar content (FAO Irrigation and Drainage Paper 66, Steduto et al. 2012). South African model studies run 12-month ratoon crops from fixed start months, and results differ sharply between April and October starts (Jones et al. 2015); mill studies use each mill's own 12- or 24-month cycle (Ngcobo et al. 2023). Much African cane is irrigated, so drought matters less than heat.

**Oil palm.** Yield responds to drought years later. In Ghana the water balance about 30, 20 and 8 months before harvest predicted bunch yield best (Rhebergen et al. 2019). A current-year window does not match current-year yield.

### Options

| Option | For | Against |
|---|---|---|
| Whole year (calendar or crop year) | No calendar needed; matches "all year" in MIRCA and FAO; simple to explain | Dilutes stress in the sensitive months; counts cool-season low growth (tea) as harm; weaker fits than sub-seasons in the studies that compared them (Rigden et al. 2020; Asante et al. 2021) |
| Fixed phenophase months by region | Closest to the biology; matches the best empirical fits | Needs a table by region that does not exist for most of Africa; East African coffee has two flowerings; months move with the rains |
| Window anchored on rainfall onset | Uses the `onset` stage already built (decision 0011); coffee flowering is triggered by the first rains after the dry spell; moves with each year | Tested only for annual crops; the dry season itself, not the wet one, is the stress window for cocoa and tea |
| Dry season, defined from the rainfall climatology | Strongest signal for cocoa and tea; the cumulative-anomaly method of decision 0011 already gives cessation and onset | Not the right window for heat at coffee flowering |
| Lagged (previous year included) | Previous-year conditions mattered for cocoa and tea | Doubles the windows; hard to separate from the current year |

### Proposal

Give each perennial a **crop year** (twelve months, starting at the onset of the main rains) as its base window, plus **one or two named sensitive windows** for the stage-weighted hazard. All months and lengths are pending expert review.

- **Coffee:** main window from the onset of the rains that follow the dry season to about eight months later (flowering, fruit set, bean filling). Where the rainfall regime has two seasons, two windows, weighted by the share of the harvest from each flowering (to be found). Minimum temperature over the whole crop year as a separate arabica index.
- **Cocoa:** the main dry season, from cessation of the last rains to the next onset (December to February in Ghana), with a count of months below 100 mm; and pod development, the five months before each harvest peak. Previous-year dry season as a sensitivity run.
- **Tea:** the dry season from the rainfall climatology (January to April in Kenya); whole year at daily steps for heat above about 30 °C. No window below the base temperature counts as heat or drought harm.
- **Banana and plantain:** drought over a rolling 12 months (in effect the crop year, since bunches are harvested in every month); heat counted all year.
- **Cassava:** establishment window from onset to onset plus about 150 days (the first five months), as the main drought window; heat over 12 months from onset. Uses the onset stage as for annual crops.
- **Sugarcane:** a 12-month crop year from onset for rain-fed cane; drought scored from about month 4 to one month before the end, leaving out the pre-harvest dry-off; heat all year. Drought flagged as not applicable where cane is irrigated (decision 0004, point 8).
- **Oil palm:** water deficit over the previous one to two crop years (lags near 8, 20 and 30 months), not the current year.
- **Coconut, rubber, citrus, tropical and temperate fruit:** crop year only, flagged `perennial_default`, until evidence is found.

Reasons: it reuses the onset and cessation the pipeline already computes, it needs no new calendar dataset, and it keeps one rule per crop that a reader can check. It does not capture differences between varieties, shade systems or altitude bands beyond what the rainfall does.

## Recommended order for annual crops

Revised 8 Dec 2026 after the second pass ([sowing and cycle length](sowing-and-cycle-length.md)). The 6 Dec order put GGCMI phase 3 first for cereals; country checks showed it keeps the minor season in much of Kenya and runs long in southern Africa, so it is now a check only.

1. **Stage shares within the season: Concern (2017).** Its stage durations, scaled to the total length, place the heat windows of decision 0007. For a crop without Concern stages, use one stage for the whole season.
2. **Total length, sowing to physiological maturity, by crop group:**
   1. **Maize, common bean, wheat, potato, highland sorghum: thermal time** to maturity per maturity class, turned into days per cell from the climatological daily mean temperature. Calibrate each class so that its days match the country medians of step 2.2 where they exist. Reason: most of the 90-day to 240-day spread in maize is temperature. Against: base temperature (8 or 10 °C) and maturity class by place are not known.
   2. **Lowland legumes and oilseeds (cowpea, groundnut, soybean, sesame, pigeon pea, bambara groundnut), sweet potato, yam: fixed days by country**, in this order: the pooled ERA and CAROB trial median where a crop has at least 10 season-sites in the country, less the harvest gap; the FAO Crop Calendar tool's country median (licence pending); GEOGLAM planting to ripening; the sub-Saharan median of dataset medians. Count a trial found in both ERA and CAROB once.
   3. **West African sorghum and millet landraces in the Sudan and northern Guinea savannas: a photoperiod rule.** Flowering about 10 days before the mean end of the rains, maturity 30 to 35 days later, with at least 60 days after sowing. In the Sahel proper, fixed days (85 to 100) capped near the mean end of the rains plus 15 days.
   4. **Rice: RiceAtlas** cycle length by unit and season, less seedling age, once downloaded.
   5. **Concern (2017) summed durations**, then **120 days, flagged** `cycle_default`.
3. **GGCMI phase 3, the FAO tool and GEOGLAM as checks:** flag a cell where the length differs from the trial median by more than 60 %, the ERA rule.
4. **End at maturity.** Where a source gives harvest, subtract a crop gap (maize about 21 days, sorghum and groundnut 7 to 14, soybean 14 to 21, legumes about 7).

This changes the order in decision 0011, which puts Concern first and GGCMI third. One length per crop cannot hold both a 90-day lowland maize and a 240-day highland maize, and the hazard window moves with it.

## Open questions

1. FAO Crop Calendar tool: CC4A ruling on its licence (the tool states none; FAO's catalogue lists the same data as CC BY 4.0 and as CC BY-NC-SA 4.0). Its zones have names, not shapes; Kenya's use Jaetzold codes and need a zone layer.
2. Should the window length vary by year? The second pass suggests fixed lengths per cell from the climate normal, with year-by-year thermal time as a sensitivity run.
3. Base temperature and maturity class by place for thermal time; no survey of early against late maize area exists.
4. Pooling ERA and CAROB needs a trial-level match, not only the DOI match of the ERA × Carob audit.
5. Coffee: the share of the harvest from each flowering in bimodal areas, and the months of Kath et al. (2022) for Ethiopia, Kenya, Uganda and Tanzania.
6. Tea in Malawi and southern Tanzania: dry-season months need a source.
7. Whether MapSPAM's split of coffee into arabica and robusta needs separate windows (arabica highlands, robusta lowlands).

Settled on 8 Dec: the FAO tool's code 0113 is grain maize and 0027 is common bean (0026 is proso millet before 2025); the FAO-against-trials maize gap comes from different countries and harvest against maturity.

## References

Each DOI was checked on Crossref (or DataCite for datasets) on 6 Dec 2026: it resolves and the title and authors match. "Read" says what was read for this note.

**Calendars**

- Dimou M, Meroni M, Rembold F (2018). *Development of a national and sub-national crop calendars data set compatible with remote sensing derived land surface phenology.* EUR 29327 EN, JRC112670. Publications Office of the European Union. <https://doi.org/10.2760/25859> (resolves at the Publications Office; not a Crossref DOI). Read: abstract and data section.
- Franch B, Cintas J, Becker-Reshef I, Sanchez-Torres MJ, Roger J, Skakun S and others (2022). Global crop calendars of maize and wheat in the framework of the WorldCereal project. *GIScience & Remote Sensing* 59: 885–913. <https://doi.org/10.1080/15481603.2022.2079273> Read: abstract; dataset page.
- Iizumi T, Kim W, Nishimori M (2019). Modeling the global sowing and harvesting windows of major crops around the year 2000. *Journal of Advances in Modeling Earth Systems* 11: 99–112. <https://doi.org/10.1029/2018MS001477> Article CC BY-NC-ND 4.0: cited for what the product is, no numbers taken. Read: abstract.
- Jägermeyr J, Müller C, Ruane AC, Elliott J, Balkovic J, Castillo O and others (2021). Climate impacts on global agriculture emerge earlier in new generation of climate and crop models. *Nature Food* 2: 873–885. <https://doi.org/10.1038/s43016-021-00400-y> Read: abstract and the supplementary section "GGCMI crop calendar".
- Jägermeyr J, Müller C, Minoli S, Ray D, Siebert S (2021). GGCMI Phase 3 crop calendar (v1.01). Zenodo. <https://doi.org/10.5281/zenodo.5062513> Read: record; rain-fed files analysed as above. (The paper's supplement cites the calendar as 10.5281/zenodo.4954582, which the main text gives for fertilizer inputs; 5062513 is the record that holds the calendar files.)
- Kebede EA, Oluoch KO, Siebert S, Mehta P, Hartman S, Jägermeyr J and others (2025). A global open-source dataset of monthly irrigated and rainfed cropped areas (MIRCA-OS) for the 21st century. *Scientific Data* 12: 208. <https://doi.org/10.1038/s41597-024-04313-w> Article CC BY-NC-ND 4.0 (data CC BY 4.0): cited for what the dataset is, no numbers taken from the article. Read: full text (methods and data records).
- Kotsuki S, Tanaka K (2015). SACRA – a method for the estimation of global high-resolution crop calendars from a satellite-sensed NDVI. *Hydrology and Earth System Sciences* 19: 4441–4461. <https://doi.org/10.5194/hess-19-4441-2015> Read: abstract.
- Laborte AG, Gutierrez MA, Balanza JG, Saito K and others (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4: 170074. <https://doi.org/10.1038/sdata.2017.74> Not read; cited as a GGCMI input.
- Becker-Reshef I, Barker B, Mobley K and others (2025). GEOGLAM Crop Monitor Sub-National Crop Calendars (v1.3). Zenodo. <https://doi.org/10.5281/zenodo.15850408> Read: record description.
- Portmann FT, Siebert S, Döll P (2010). MIRCA2000—Global monthly irrigated and rainfed crop areas around the year 2000: a new high-resolution data set for agricultural and hydrological modeling. *Global Biogeochemical Cycles* 24: GB1011. <https://doi.org/10.1029/2008GB003435> Read: abstract; data pages.
- Rembold F, Meroni M, Urbano F, Csak G, Kerdiles H, Perez-Hoyos A and others (2019). ASAP: A new global early warning system to detect anomaly hot spots of agricultural production for food security analysis. *Agricultural Systems* 168: 247–257. <https://doi.org/10.1016/j.agsy.2018.07.002> Not read; cited for the dataset.
- Sacks WJ, Deryng D, Foley JA, Ramankutty N (2010). Crop planting dates: an analysis of global patterns. *Global Ecology and Biogeography* 19: 607–620. <https://doi.org/10.1111/j.1466-8238.2010.00551.x> Read: abstract; data page and file list.
- Waha K, van Bussel LGJ, Müller C, Bondeau A (2012; online 2011). Climate-driven simulation of global crop sowing dates. *Global Ecology and Biogeography* 21: 247–259. <https://doi.org/10.1111/j.1466-8238.2011.00678.x> Read: abstract.
- Waha K, Müller C, Bondeau A, Dietrich JP, Kurukulasuriya P, Heinke J, Lotze-Campen H (2013). Adaptation to climate change through the choice of cropping system and sowing date in sub-Saharan Africa. *Global Environmental Change* 23: 130–143. <https://doi.org/10.1016/j.gloenvcha.2012.11.001> Read: full text (PIK copy), 8 Dec.
- Waha K, Dietrich JP, Portmann FT, Siebert S and others (2020). Multiple cropping systems of the world and the potential for increasing cropping intensity. *Global Environmental Change* 64: 102131. <https://doi.org/10.1016/j.gloenvcha.2020.102131> Read: abstract.
- CAROB, standardised agricultural research data: framework and code at <https://github.com/reagro/carob>; CC-licensed bundle `carob_all_202611-cc.zip` from <https://geodata.ucdavis.edu/carob/>. Web resource, no DOI; each dataset carries its own licence and citation in the bundle's metadata files. Read: metadata and data files as analysed above.
- FAO Crop Calendar tool, <https://cropcalendar.apps.fao.org/>; FAO GIEWS country briefs; FEWS NET seasonal calendars. Web resources, no DOI. Read: API records for 35 countries; GIEWS index and Kenya brief; FEWS NET Kenya page.
- Concern Worldwide (2017): see [decision 0006](../decisions/0006-heat-tiers.md).

**Coffee, cocoa, tea**

- Abdulai I, Vaast P, Hoffmann MP, Asare R and others (2018). Cocoa agroforestry is less resilient to sub-optimal and extreme climate than cocoa in full sun. *Global Change Biology* 24: 273–286. <https://doi.org/10.1111/gcb.13885> Read: abstract.
- Asante PA, Rozendaal DMA, Rahn E, Zuidema PA and others (2021). Unravelling drivers of high variability of on-farm cocoa yields across environmental gradients in Ghana. *Agricultural Systems* 193: 103214. <https://doi.org/10.1016/j.agsy.2021.103214> Read: full text.
- Asante PA, Rahn E, Anten NPR, Zuidema PA and others (2025). Climate change impacts on cocoa production in the major producing countries of West and Central Africa by mid-century. *Agricultural and Forest Meteorology* 362: 110393. <https://doi.org/10.1016/j.agrformet.2025.110393> Read: full text.
- Black E, Pinnington E, Wainwright C, Lahive F and others (2021). Cocoa plant productivity in West Africa under climate change: a modelling and experimental study. *Environmental Research Letters* 16: 014009. <https://doi.org/10.1088/1748-9326/abc3f3> Read: full text.
- Camargo ÂP, Camargo MBP (2001). Definição e esquematização das fases fenológicas do cafeeiro arábica nas condições tropicais do Brasil. *Bragantia* 60: 65–68. <https://doi.org/10.1590/S0006-87052001000100008> Read: full text.
- Craparo ACW, Van Asten PJA, Läderach P, Jassogne LTP and others (2015). *Coffea arabica* yields decline in Tanzania due to climate change: global implications. *Agricultural and Forest Meteorology* 207: 1–10. <https://doi.org/10.1016/j.agrformet.2015.03.005> Read: abstract.
- Craparo ACW, Van Asten PJA, Läderach P, Jassogne LTP and others (2021). Warm nights drive *Coffea arabica* ripening in Tanzania. *International Journal of Biometeorology* 65: 181–192. <https://doi.org/10.1007/s00484-020-02016-6> Read: abstract.
- DaMatta FM, Ramalho JDC (2006). Impacts of drought and temperature stress on coffee physiology and production: a review. *Brazilian Journal of Plant Physiology* 18: 55–81. <https://doi.org/10.1590/S1677-04202006000100006> Read: full text.
- De Costa WAJM, Mohotti AJ, Wijeratne MA (2007). Ecophysiology of tea. *Brazilian Journal of Plant Physiology* 19: 299–332. <https://doi.org/10.1590/S1677-04202007000400005> Read: full text.
- Kath J, Byrareddy VM, Craparo A, Nguyen-Huy T and others (2020). Not so robust: robusta coffee production is highly sensitive to temperature. *Global Change Biology* 26: 3677–3688. <https://doi.org/10.1111/gcb.15097> Read: abstract.
- Kath J, Craparo A, Fong Y, Byrareddy V and others (2022). Vapour pressure deficit determines critical thresholds for global coffee production under climate change. *Nature Food* 3: 871–880. <https://doi.org/10.1038/s43016-022-00614-8> Read: abstract.
- Läderach P, Martinez-Valle A, Schroth G, Castro N (2013). Predicting the future climatic suitability for cocoa farming of the world's leading producer countries, Ghana and Côte d'Ivoire. *Climatic Change* 119: 841–854. <https://doi.org/10.1007/s10584-013-0774-8> Read: full text (author version).
- Lahive F, Hadley P, Daymond AJ (2019). The physiological responses of cacao to the environment and the implications for climate change resilience. A review. *Agronomy for Sustainable Development* 39: 5. <https://doi.org/10.1007/s13593-018-0552-0> Read: full text.
- Lwiza F, Barkley A (2025). Climate variation effect on Robusta coffee (*Coffea canephora*) yield in Uganda. *Regional Environmental Change* 25: 50. <https://doi.org/10.1007/s10113-025-02370-4> Read: abstract.
- Rigden AJ, Ongoma V, Huybers P (2020). Kenyan tea is made with heat and water: how will climate change influence its yield? *Environmental Research Letters* 15: 044003. <https://doi.org/10.1088/1748-9326/ab70be> Read: full text.
- Rwigi SK, Oteng'i SBB (2009). Influence of climate on tea yields in Mount Kenya region. *Journal of Meteorology and Related Sciences* 3: 3–12. <https://doi.org/10.20987/jmrs.1.10.2009> Read: full text.
- Sitienei B, Juma S, Opere E (2017). On the use of regression models to predict tea crop yield responses to climate change: a case of Nandi East, Sub-County of Nandi County, Kenya. *Climate* 5: 54. <https://doi.org/10.3390/cli5030054> Read: abstract.

**Banana, cassava, sugarcane, oil palm**

- Jarvis A, Ramirez-Villegas J, Herrera Campo BV, Navarro-Racines C (2012). Is cassava the answer to African climate change adaptation? *Tropical Plant Biology* 5: 9–29. <https://doi.org/10.1007/s12042-012-9096-7> Read: abstract.
- Jones MR, Singels A, Ruane AC (2015). Simulated impacts of climate change on water use and yield of irrigated sugarcane in South Africa. *Agricultural Systems* 139: 260–270. <https://doi.org/10.1016/j.agsy.2015.07.007> Read: full text (repository copy).
- Ngcobo SI, Hill TR, Jewitt G, Archer E (2023). A yield gap analysis to assess vulnerability of commercial sugarcane to climatic extremes. *Journal of Agriculture and Food Research* 14: 100734. <https://doi.org/10.1016/j.jafr.2023.100734> Read: full text.
- Okogbenin E, Setter TL, Ferguson M, Mutegi R, Ceballos H and others (2013). Phenotypic approaches to drought in cassava: review. *Frontiers in Physiology* 4: 93. <https://doi.org/10.3389/fphys.2013.00093> Read: full text.
- Rhebergen T, Fairhurst T, Giller KE, Zingore S (2019). The influence of water and nutrient management on oil palm yield trends on a large-scale plantation in Ghana. *Agricultural Water Management* 221: 377–387. <https://doi.org/10.1016/j.agwat.2019.05.003> Read: full text (as a thesis chapter).
- Schlenker W, Lobell DB (2010). Robust negative impacts of climate change on African agriculture. *Environmental Research Letters* 5: 014010. <https://doi.org/10.1088/1748-9326/5/1/014010> Read: full text.
- Steduto P, Hsiao TC, Fereres E, Raes D (2012). *Crop yield response to water.* FAO Irrigation and Drainage Paper 66, sugarcane section. FAO, Rome. <https://www.fao.org/4/i2800e/i2800e.pdf> No DOI, so not Crossref-checked. Read: sugarcane section.
- Turner DW, Fortescue JA, Thomas DS (2007). Environmental physiology of the bananas (*Musa* spp.). *Brazilian Journal of Plant Physiology* 19: 463–484. <https://doi.org/10.1590/S1677-04202007000400013> Read: full text.
- van Asten PJA, Fermont AM, Taulya G (2011). Drought is a major yield loss factor for rainfed East African highland banana. *Agricultural Water Management* 98: 541–552. <https://doi.org/10.1016/j.agwat.2010.10.005> Read: full text (as a chapter of the third author's thesis).
- Varma V, Bebber DP (2019). Climate change impacts on banana yields around the world. *Nature Climate Change* 9: 752–757. <https://doi.org/10.1038/s41558-019-0559-9> Read: full text.

Research agents in this session searched and read the perennial literature from open copies. "Abstract" means the full text was not open.
