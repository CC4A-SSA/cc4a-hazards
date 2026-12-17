# Sowing dates and cycle length for annual crops in sub-Saharan Africa

**Status:** Research note, 8 Dec 2026. Literature, datasets and one data check; no pipeline change. Pending expert review. It extends [crop calendars for sub-Saharan Africa](crop-calendars-africa.md) and leaves perennials to [perennial windows](perennial-windows.md).

## Summary

- **Sow at the rainfall onset, with a window round it.** Where the cumulative-anomaly onset of decision 0011 has been checked against agronomic onset, the gap runs from about 0 (Senegal) to 16 days later (one coastal Tanzanian station). No study gives a regional offset that transfers. In our own data, GGCMI3 planting falls on the onset in Kenya (median 0 days) and 16 to 21 days after it for Sahel sorghum, millet and groundnut.
- **Farmers do not follow each year's onset closely.** Across six LSMS-ISA countries, planting moved about 0.6 to 0.7 days per week of later onset. A yearly onset is right for drought; for the window's position it overstates the year-to-year shift.
- **Cycle length should follow temperature for most crops.** Much of the 90-day to 240-day spread in maize is altitude: highland H614 takes 2.2 times the days of lowland early maize, but only about 1.25 times the thermal time. Use thermal time for maize, bean, wheat, potato and highland sorghum; fixed days for lowland legumes; a photoperiod rule for West African sorghum and millet landraces.
- **GGCMI phase 3 should not set cycle length.** It keeps one season per cell. In much of Kenya it keeps the short rains (Nakuru maize 89 days). In southern Africa its maize runs about 195 days, longer than the FAO tool (105 to 135) and the trials (139 to 179).
- **The FAO tool and the trials agree where both exist.** The maize gap (FAO 105 days against trials 134 to 144) comes from different countries, not disagreement. Kenya: FAO 148, CAROB 145.
- **Windows should end at physiological maturity.** Trials and most calendars record harvest, which comes 7 to 35 days later, depending on crop.
- **Second-season shares vary within countries.** Kenya's short rains give 14 % of maize nationally but 79 % in Kitui. National weights must not be applied to counties.

## 1. Sowing against rainfall onset

### Literature

| Question | Finding | Source |
|---|---|---|
| Cumulative-anomaly onset against agronomic onset, Senegal | Not significantly different from the national modified Sivakumar rule (the paper names the method after Liebmann, as used by Dunning et al.); at the 80 % date the gap is −1, −4 and +9 days by zone. Sowing at it gave the fewest dry spells after sowing in simulations | Joseph et al. 2023 |
| Same, Kibaha station, coastal Tanzania, short rains | Cumulative-anomaly onset 16 days later on average (16 Nov against 31 Oct) than the national threshold onset, about 40 days in some years; it screens out false starts | Roy et al. 2024 |
| Sowing at the cumulative-anomaly onset, Ethiopia | Raised simulated maize yield over the fixed calendar on 75 % of the area; onset was weeks later than usual planting in the central highlands, earlier in the eastern semi-arid highlands | Lala et al. 2021 |
| Spread among agronomic definitions, West Africa | About a month between definitions; a dry-spell test can delay onset by over 28 days | Fitzpatrick et al. 2015 |
| How farmers sow, south-west Niger | 1,551 sowings: most just after a wet spell of 10 mm or more; dry sowing up to 40 % in one village; about 22 % failed after dry spells | Marteau et al. 2011 (abstract) |
| Planting against onset, LSMS-ISA in Ethiopia, Malawi, Mali, Niger, Nigeria, Tanzania | A week's later onset delayed planting by about 0.6 to 0.7 days; false onsets in 4.5 % of plot-years, about 26 days before the true onset | Kim Taveras 2025 (job market paper) |
| Planting cues, Zambia | Soil moisture (43 %), several rainy days (35 %), first heavy rain (12 %), fixed date (under 10 %) | Waldman et al. 2019 |
| Planting against WRSI start of season, Kenya | Most farmers planted within 20 days of it | Krell et al. 2022 (abstract) |
| False starts, Uganda and Sahel | Probability 0 to 53 % by place in Uganda; twice as likely in dry years in the Sahel | Ocen et al. 2021; Porkka et al. 2021 |
| Constraints | Draught power and seed, not rain, set planting in parts of Botswana and Malawi | Simelton et al. 2013 |

### Data check: calendar planting against the pipeline's onset

Planting date in each calendar less the onset of the `onset` stage (median over the years), in days, weighted by MapSPAM 2020 rain-fed physical area of the crop. A calendar date is compared with the nearer onset where the rainfall has two seasons. Positive means after the onset.

| Run | Calendar, crop | Crop area, kha | Median | Middle half | Within 30 days |
|---|---|---|---|---|---|
| Kenya | GGCMI3 maize | 3,101 | 0 | −8 to +11 | 87 % |
| Kenya | GGCMI3 sorghum | 554 | +4 | −2 to +12 | 88 % |
| Kenya | GGCMI3 bean | 1,283 | +15 | +5 to +23 | 83 % |
| Kenya | GGCMI3 groundnut | 268 | +14 | +4 to +22 | 96 % |
| Kenya | ASAP greenness start, maize area | 2,998 | +13 | +5 to +20 | 90 % |
| Sahel | GGCMI3 maize | 10,055 | +2 | −26 to +24 | 62 % |
| Sahel | GGCMI3 sorghum | 13,602 | +16 | +8 to +23 | 91 % |
| Sahel | GGCMI3 millet | 10,555 | +21 | +13 to +28 | 81 % |
| Sahel | GGCMI3 groundnut | 8,581 | +16 | +7 to +27 | 78 % |
| Sahel | ASAP greenness start, sorghum area | 13,420 | +22 | +8 to +30 | 72 % |
| Sahel | ASAP greenness start, millet area | 10,373 | +26 | +16 to +34 | 62 % |

GGCMI3 millet in Kenya (+110) and bean in the Sahel (−126) are left out: both are MIRCA month ranges with little crop area behind them.

FAO tool sowing windows by country, against the onset weighted by the crop's area (day of year; median over the tool's zones and seasons): Kenya maize, early sowing day 86 and late sowing day 104, onset 80; Senegal pearl millet 143 to 195, onset 178; Niger sorghum 151 to 208, onset 168; Chad millet 134 to 180, onset 166. The window midpoints sit within about 15 days of onset; in the Sahel the windows open two to five weeks before it, which fits dry sowing. GEOGLAM's Kenya long-rains maize planting stage starts on day 60, 20 days before the onset.

Rerun (writes nothing to the repository):

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run --with rasterio --with matplotlib --with xarray \
    --with netcdf4 python scripts/compare_planting_with_onset.py \
    runs/kenya.yaml GGCMI_DIR ASAP_DIR spam2020V1r2_SSA_A_TR.csv OUT.txt
```

`GGCMI_DIR` holds the rain-fed files of Zenodo record 5062513; `ASAP_DIR` as in decision 0011; the last input is the rain-fed physical area table of MapSPAM 2020 (Atlas release). Repeat with `runs/sahel.yaml`.

### Recommendation

Sowing date = the cell's rainfall onset, with no regional offset, inside a window of about −10 to +20 days for sensitivity. Reasons: the cumulative-anomaly onset skips false starts, matches agronomic onset within days in Senegal, and sits on GGCMI3 planting in Kenya. The Sahel's +16 to +21 days for cereals is inside the window. Against: no study tests the window width; it misses the crop sown on a false start (about 22 % of sowings in Niger); and farmers follow the yearly onset only weakly. For the window's position, use the mean onset, and keep the yearly onset for the drought hazard and failed seasons; a sensitivity run uses the yearly onset. A false-start hazard (a dry spell soon after an early rain before the onset) could be added later.

## 2. Cycle length: days, thermal time or photoperiod

### Evidence

| Crop, class | Days | Thermal time, °C·d | Base temperature | Source |
|---|---|---|---|---|
| Maize, highland late hybrid H614, Trans Nzoia, Kenya (mean 18 °C) | 98 to anthesis, 191 to maturity | Cultivar coefficients P1 291, P5 921 | 8 | Kipkulei et al. 2022 |
| Maize, CIMMYT East African hybrids (catalogue means, to anthesis) | Early 68, intermediate 76, late 83, highland late 90 | 808, 807, 840, 767 | Not stated | CIMMYT maize catalogue (web) |
| Maize, Kenya day classes by temperature | 70–130 above 20 °C; 120–200 at 17.5–20 °C; 200–300 at 15–17.5 °C | About 1,400–1,600 in every class (base 10; computed from the table) | 10 | Kassam et al. 1991 (FAO report) |
| Sorghum, Ethiopia, early and late landrace | | Emergence to floral initiation 347 and 450; anthesis to maturity 819 and 801 | 6.0–6.6 | Tirfessa et al. 2023; no significant photoperiod effect |
| Sorghum, Mali, CSM63E and CSM335 | | Flowering to maturity 484 and 518; photoperiod slope 126 and 226 °C·d per hour | APSIM | Diancoumba et al. 2024 |
| Pearl millet, Namibia, improved, hybrid, landrace | | To flowering 832, 900, 1,058; to maturity 1,480, 1,686, 2,124 | 10 | Ausiku et al. 2022 |
| Rice, Sahel 108, Senegal | 103 to 163 to maturity by season | | | Kouadio et al. 2025 |
| Common bean, 25 genotypes, 780–2,200 m | 26 to 80 to flowering | | 7.1–13.2, optimum 20.4–23.3 | Qi et al. 1998 (abstract) |

Thermal times on different base temperatures cannot be mixed. Global models that derive thermal needs from crop calendars put maize 0.5 to 1.5 months off in its main regions, warm regions worst (van Bussel et al. 2015, abstract). Minoli et al. (2022) use one thermal phase and no photoperiod, with country errors up to about 30 days.

**Photoperiod.** In Mali, a 30-day delay in sowing (17 June to 18 July) shortened sowing to flag leaf by about 23 days in photoperiod-sensitive sorghum, so flag-leaf date moved only about 7 days; a weakly sensitive variety moved about 27 days (Sissoko et al. 2018). Flowering falls in a narrow September window because the end of the rains varies less than the onset (Diancoumba et al. 2024). Panicle initiation of landraces fell in August for sowings from January to July (Clerget et al. 2021). 61 % of 424 West and Central African pearl millet landraces respond to photoperiod (Haussmann et al. 2012, citing their 2007 study). Crop models: SARRA-H runs the sensitive phase on day length and the rest on thermal time (Sultan et al. 2013); critical photoperiods of local millet and sorghum lie near 13.0 to 13.35 hours (Sanon et al. 2014, abstract). Adapted varieties flower 0 to 20 days before the end of the rains, the criterion used to map adaptation in Mali (Sissoko et al. 2018). Improved varieties covered 3 to 41 % of sorghum and millet area in Burkina Faso, Mali, Niger, Nigeria and Senegal in 2009, and some improved Malian sorghums are themselves sensitive (Walker and Alwang 2015).

**Which classes farmers grow.** No survey gives early against late maize area by country or altitude. Modern maize varieties cover 82 % of maize area in East Africa, 55 % in southern Africa and 36 % in West Africa, and single varieties dominate in places: BH540 (intermediate) on about 36 % of Ethiopia's maize area, SC403 on about 38 % of Malawi's (Abate et al. 2017). The route to a class map is to give each dominant named variety its maturity class.

### Recommendation by crop group

| Crop group | Method | Pros | Cons |
|---|---|---|---|
| Maize, common bean, wheat, potato, highland sorghum (Ethiopia), irrigated or dry-season rice | Thermal time to maturity per maturity class, turned into days per cell from the climatological daily mean temperature | Follows altitude, the main source of the spread; one class number per crop; matches physiology | Base temperature uncertain (8 or 10 °C for maize shifts the highland-to-lowland ratio by about 18 %); temperature error passes straight into length (a 1.45 °C error in the daily mean shortens H614 by about 25 days); class by place unknown |
| West African sorghum and millet landraces in the Sudan and northern Guinea savannas (about 600–1,100 mm) | Photoperiod rule: flowering about 10 days before the mean end of the rains (the `onset` stage's climatological cessation), maturity 30 to 35 days later, but at least 60 days of vegetative growth after sowing | Matches the field response; late sowing gives a shorter season, as in the field | Needs the mean cessation (not the year's, to avoid circularity); wrong for insensitive improved varieties (20 to 40 % of area in Mali, Nigeria, Senegal) |
| Sahel sorghum and millet (under about 600 mm) | Fixed days: about 85–95 for early millet, 90–100 for early sorghum, capped near the mean end of season plus 15 days | Dominant cultivars are early and weakly sensitive; simple | Misses residual sensitivity in some landraces |
| Lowland legumes and oilseeds (cowpea, groundnut, soybean in the lowlands, sesame), upland rice | Fixed days by country: trial medians where at least 10 season-sites, else FAO tool, else GEOGLAM | Little temperature range in the lowlands, so thermal time adds little | No warming response |
| Cassava, sugarcane, banana | See the perennial note | | |

Days or thermal time are fixed per cell from the climate normal; year-by-year thermal time is a sensitivity run. This keeps the windows steady against noise in daily temperature. Expect two to four weeks of error against observed calendars whatever the method.

## 3. Sources examined in this pass

| Source | What it gives | Unit, years | Method | Licence | Use here |
|---|---|---|---|---|---|
| FAO Crop Calendar tool | Early and late sowing, harvest window, growing period in days, variety notes | Zone within country; most records dated Feb 2021 (likely a migration date), 2025 updates for Mozambique, Zambia, Zimbabwe | Expert input, validated by national authorities (FAO pages) | The tool states none. FAO's Hand-in-Hand catalogue lists the same data as CC BY 4.0 (by-country tables) and as CC BY-NC-SA 4.0 ("Crops" record). No CC4A ruling yet | Fixed-day lengths and sowing windows by country. Zones have names, not shapes (endpoint `countries/{code}/aez`); Kenya's use Jaetzold codes, mappable with a zone layer; Ethiopia's are moisture classes; Mali 5 zones; Nigeria not usable |
| JRC ASAP admin-1 calendar (Dimou et al. 2018) | Start and end of planting and of harvest, by dekad | First sub-national level, 80 countries; 2018 | FAO, USDA and IRRI calendars matched to satellite phenology | European Commission reuse policy; CC BY 4.0 copy on the World Bank catalogue | A check; it is GGCMI3's African input. Kenya long-rains maize runs about 269 days planting to harvest |
| GEOGLAM Crop Monitor calendars v1.3 | Start day of planting, vegetative, ripening-through-harvest, end of season | First sub-national level; current | Partners, GIEWS, FEWS NET, ministries | CC BY 4.0 | Planting to ripening start: maize 122 days median (170 regions, 28 countries), sorghum 123, millet 123, rice 138. Season order by production, not shares |
| RiceAtlas (Laborte et al. 2017) | Planting and harvest start, peak, end; cycle length; seedling age; up to three seasons | 966 units in 42 African countries; static, around 2010 | AfricaRice and FAO, expert reviewed | CC0 (data) | Should replace GGCMI and MIRCA rice windows. Download needs a form, by hand |
| Global Yield Gap Atlas, now YPYGA | Yield potential and gaps by station; no sowing or maturity dates in the public tool | 16 sub-Saharan countries | Agronomists give sowing windows and maturity; cultivars calibrated to them | CC BY-NC-SA 4.0 | The station runs behind it (Alimagham et al. 2024 dataset, CC BY 4.0: daily development stage for 109 stations, maize, millet, sorghum, wheat, 1995–2014) would give calibrated thermal time per station. Download behind a browser check, by hand |
| HarvestStat Africa (Lee et al. 2025) | Production by season for 22 of 33 countries | First or second sub-national level | Harmonised national statistics | Article CC BY 4.0; repository licence not named | Second-season shares. Its planting and harvest months are national FEWS NET calendars, not crop timing |
| FEWS NET livelihood calendars | Planting and harvest months by livelihood zone and crop | 11 countries (not Ethiopia, Kenya, Tanzania, Zambia, Zimbabwe, Mozambique); baselines 2013–2026 | Farmer focus groups | Attribution policy, not an open licence; no CC4A ruling | A month-level check only |
| USDA FAS IPAD calendars | Bar charts of planting and harvest per country | Country or two zones | Not documented | US public domain | A sanity check only |
| LSMS-ISA | Plot-level planting month (half-month in Malawi), harvest month | 8 countries | Household surveys | Registration needed | Best ground truth for sowing spread; not downloaded |
| Regional and national agromet (PRESASS, GHACOF, SARCOF, NiMet, Kenya, Ethiopia, Uganda, Rwanda, Tanzania, Malawi, Ghana) | Onset forecasts as tercile maps; national season definitions | Region, zone or state | Forecast consensus; national rules (for example Kenya: 20 mm in 3 days, no 7-day dry spell in the next 21) | Mostly not stated | Rules and season names, not calendars. Ethiopia's Meher and Belg are assigned by harvest month |
| Land-surface phenology (MODIS MCD12Q2 v6.1, VIIRS VNP22Q2, ASAP v5, Copernicus) | Greenup, peak, senescence, dormancy, up to two cycles | 500 m (MODIS, VIIRS), 300 m (Copernicus); 2001–2024 (MODIS) | Satellite | NASA open data; EC reuse policy | A check on season timing, not sowing. In southern Mali, satellite start came 30 to 52 days before modelled crop start (Vintrou et al. 2014) |
| Rule-based models: Waha et al. 2012, 2013; Minoli et al. 2019, 2022; ISIMIP3 calendars | Sowing from rainfall seasonality (P/PET) or temperature; maturity from wet-season end plus grain fill, or thermal units | 0.5°; ISIMIP3 yearly 1850–2014 and scenarios | Models | Articles; ISIMIP data CC BY 4.0 per its site | The rules behind GGCMI3 and ISIMIP3. Waha 2012 misses East African maize by over five months; weakest in bimodal regions |
| New 2022–2026 products | GCPE (crop phenological events, 0.5°, around 2000); AgWise maize planting dates for Kenya and Rwanda (2002–2023, satellite); Chevuru et al. 2026 (simulated yields for sowing dates, no maturity dates) | | | GCPE CC BY 4.0 per the agent's reading; AgWise CC BY-NC-SA, no data link | None replaces the sources above |

FAO tool labels: code 0113 ("Corn, sweet" in English) is grain maize; the 2025 updates add 0338 "Corn". Code 0027 ("Bean, broad green") is common bean. Code 0026 ("Bean") is proso millet in the Kenya and Sudan records before 2025 and common bean in the 2025 updates. Code 0028 is faba bean.

## 4. Country comparison

Median length in days. FAO tool: midpoint of each zone's range, median over zones and seasons (maize codes 0113 and 0338; common bean 0027 and 2025 records of 0026). CAROB: planting to harvest, season-sites, rain-fed trials, open licences (only ND excluded). GGCMI3: growing-season length at each MapSPAM cell, weighted by rain-fed area. GEOGLAM: planting-stage start to ripening-stage start, main season.

| Crop | Country | FAO tool | CAROB (n) | GGCMI3 | GEOGLAM |
|---|---|---|---|---|---|
| Maize | Kenya | 148 | 145 (19) | 89 | 122 |
| Maize | Ethiopia | 134 | 199 (23) | 204 | 123 |
| Maize | Uganda | 115 | 149 (15) | 94 | 120 |
| Maize | Malawi | 135 | 179 (111) | 194 | 120 |
| Maize | Zimbabwe | 130 | 139 (125) | 194 | 128 |
| Maize | Zambia | 105 | | 194 | 120 |
| Maize | Tanzania | 118 | | 194 | 158 |
| Maize | Nigeria | | 105 (61) | 89 | 76 |
| Maize | Ghana | 105 | | 89 | 99 |
| Maize | Mali | 88 | | 159 | 123 |
| Sorghum | Ethiopia | 171 | 149 (34) | 210 | 123 |
| Sorghum | Mali | 95 | 124 (54) | 150 | 108 |
| Sorghum | Nigeria | | 109 (121) | 175 | 123 |
| Sorghum | Malawi | 110 | 190 (39) | 185 | |
| Common bean | Kenya | 98 | 104 (42) | 155 | |
| Common bean | Uganda | 90 | 127 (76) | 115 | |
| Common bean | Tanzania | 88 | 104 (22) | 150 | |
| Groundnut | Tanzania | 109 | 121 (1,607) | 150 | |
| Groundnut | Nigeria | | 104 (110) | 136 | |
| Groundnut | Zimbabwe | 120 | 140 (21) | 145 | |
| Cowpea | Ghana | 65 | 77 (50) | | |
| Cowpea | Nigeria | | 75 (1,823) | | |
| Cowpea | Tanzania | 83 | 113 (32) | | |

**The maize gap explained.** The FAO tool's Africa-wide maize median (105 days) is pulled down by many lowland West and Central African countries with short seasons (Ghana, Togo, Côte d'Ivoire, Guinea, Senegal, Chad, Mali at 70 to 110 days), where there are few trials. The trial medians (CAROB 143, ERA 134; ERA 2026.1, Rosenstock et al., doi:10.7910/DVN/C3YBNN, CC BY 4.0) come mostly from East and southern Africa: 2,874 of CAROB's maize season-sites are in Rwanda. Where both exist, FAO is shorter by 0 to 65 days: Kenya −3, Zimbabwe −9, Uganda −34, Malawi −44, Ethiopia −65. Part of that is harvest against maturity: trials record harvest, 10 to 40 days after maturity. The rest is sites: trial stations in Ethiopia and Malawi sit at higher altitude than the average farm. Pending expert review.

**GGCMI3 is not a cycle-length source.** It keeps one season per cell. In Kenya it often keeps the short rains (Nakuru planting day 285, 89 days; Machakos 79), so its crop-weighted Kenya median is 89 days. It handles harvests that cross the new year correctly (Kakamega 239 days). In southern Africa its maize (194 to 199 days) follows the JRC harvest windows, which include field drying.

## 5. Second seasons

Production share of the main and second (and third) season, by country. Shares computed by the research agent from public files, where marked.

| Country | Seasons | Shares, main / second (/ third) | Source |
|---|---|---|---|
| Kenya | Long rains (plant Mar) / short rains (Oct) | Maize 86/14 nationally (20 years); beans 78/22. Short rains is the larger season in the semi-arid east: Kitui 79 %, Makueni 73 %, Machakos 66 % | HarvestStat Africa, computed |
| Uganda | Season 1 Jan–Jun / 2 Jul–Dec | 2018: maize 62/38, sorghum 81/19, millet 59/41, beans 60/40, groundnut 62/38, rice 53/47, soybean 69/31 | UBOS Annual Agricultural Survey 2018 (no licence stated) |
| Rwanda | A Sep–Feb / B Mar–Jun / C Jul–Sep | 2024: maize 81/19; sorghum 25/75; rice 49/51; beans 49/51/1; soybean 52/46/1 | NISR Seasonal Agricultural Survey 2024, CC BY 4.0 |
| Burundi | A / B / C | Maize 69/20/11; beans 22/68/11; sorghum 25/69/7 | HarvestStat, computed |
| Tanzania | Long (masika, or msimu where unimodal) / short (vuli) | Census years only: maize 75/25, sorghum 83/17, beans 44/56 | HarvestStat, computed |
| Ethiopia | Meher / Belg (by harvest month) | Belg about 5 % of cereals in a good year | FAO/WFP crop assessment 2006 (page) |
| Somalia | Gu / Deyr | Cereals about 60/40 | GIEWS country brief |
| Malawi | Main / winter (dimba) | Beans 72/28; cowpea 91/9; winter maize not recorded | HarvestStat, computed |
| Chad | Main / recession (berbéré) sorghum | Sorghum 69/31 | HarvestStat, computed |
| Ghana, southern Nigeria, eastern DRC, South Sudan | Major / minor | No split found | Gap |

Consequences for decision 0004: use the lowest administrative level available (NISR districts, UBOS sub-regions, HarvestStat first level) and years where both seasons are reported; never a national share for counties. In Tanzania, do not create a second season where the rainfall is unimodal. Ethiopian long-cycle maize and sorghum sown with the Belg rains count as Meher, so Meher sowing windows in the south and east must allow February to April. Where nothing is reported, GEOGLAM's season order and a default weight, flagged. Relay cowpea is sown 15 to 30 days after millet in the Sahel; no area shares of relay cropping were found.

## 6. Harvest against maturity

| Crop | GGCMI protocol gap, days (Elliott et al. 2015) | Other evidence | Suggested gap, days |
|---|---|---|---|
| Maize | 1 to 28; uses 21 | Mould, insect damage and aflatoxin rise each week of delay after maturity in Uganda (Kaaya et al. 2005, abstract) | 21 (14 to 35) |
| Sorghum | 0 | Seed quality best within 7 days (snippet) | 7 to 14 |
| Pearl millet | 0 | None found | 7 |
| Rice | 0 or 8 to 12 | Shattering with late harvest | 0 to 7 |
| Common bean, cowpea | 0 | Harvested dry, often in several pickings | 7 |
| Groundnut | 0 | Ghanaian farmers often harvest several weeks after maturity, with yield falling each week (Kombiok et al. 2012) | 7 to 14 |
| Soybean | 7 to 21; uses 21 | | 14 to 21 |

**Window end.** Heat and drought windows end at physiological maturity: yield is fixed then. Rain after maturity matters for drying and aflatoxin, a wet hazard, not drought. Where a source gives harvest (trials, ERA, CAROB, JRC, SAGE, MIRCA), subtract the gap above; where it gives the end of harvest (HarvestStat, GEOGLAM end of season), also subtract the length of the harvest period. GGCMI3 already gives maturity, but its maturity is fully ripe, later than physiological maturity for maize. Each gap belongs in a decision record; the zeros in the GGCMI protocol rest on weak sources.

## 7. What is still unknown

1. Licences: FAO tool (two FAO records disagree) and FEWS NET need a CC4A ruling before their numbers are republished. Until then, FAO numbers in these notes are for review.
2. Maturity class by place for maize and bean: no survey of early against late area; needs dominant varieties mapped to classes.
3. Base temperature for maize thermal time (8 or 10 °C), and the effect of the temperature correction (decision 0010) on lengths in the Kenyan highlands.
4. A map of photoperiod-sensitive against insensitive sorghum and millet area. Only Mali has a published flowering-date map.
5. The width of the sowing window round onset: no study tests it. LSMS-ISA planting months would test it; they need a registration.
6. Second-season shares for Ghana, southern Nigeria, eastern DRC and South Sudan.
7. GYGA station runs and RiceAtlas need a manual download before they can be used.

## 8. Closed or unread works worth fetching

| Work | DOI | Why | Search |
|---|---|---|---|
| Sivakumar 1988, onset for the Sahel | 10.1016/0168-1923(88)90039-1 | The agronomic onset used across West Africa | [Scholar](https://scholar.google.com/scholar?q=Predicting+rainy+season+potential+from+the+onset+of+rains+in+Southern+Sahelian+and+Sudanian+climatic+zones+of+West+Africa) |
| Marteau et al. 2011, farmers' sowing in Niger | 10.1016/j.agrformet.2011.05.018 | Sowing against onset, 1,551 sowings | [Scholar](https://scholar.google.com/scholar?q=The+onset+of+the+rainy+season+and+farmers+sowing+strategy+for+pearl+millet+cultivation+in+Southwest+Niger) |
| Kouressy et al. 2008, sorghum photoperiod adaptation | 10.1016/j.agrformet.2007.09.009 | Where insensitive types pay | [Scholar](https://scholar.google.com/scholar?q=Adaptation+to+diverse+semi-arid+environments+of+sorghum+genotypes+having+different+plant+type+and+sensitivity+to+photoperiod) |
| Abdulai et al. 2012, latitude and sowing date in sorghum | 10.1111/j.1439-037x.2012.00523.x | Models underestimate the latitude effect | [Scholar](https://scholar.google.com/scholar?q=Latitude+and+Date+of+Sowing+Influences+Phenology+of+Photoperiod-Sensitive+Sorghums) |
| Sanon et al. 2014, photoperiod of millet and sorghum | 10.1016/j.njas.2013.11.004 | Critical photoperiods by origin | [Scholar](https://scholar.google.com/scholar?q=Photoperiod+sensitivity+of+local+millet+and+sorghum+varieties+in+West+Africa) |
| van Bussel et al. 2015, global phenology of wheat and maize | 10.1111/geb.12351 | Error of thermal time from calendars | [Scholar](https://scholar.google.com/scholar?q=Simulation+of+the+phenological+development+of+wheat+and+maize+at+the+global+scale) |
| Qi et al. 1998, photothermal response of bean | 10.1017/S0014479798002026 | Bean base and optimum temperatures | [Scholar](https://scholar.google.com/scholar?q=Adaptation+to+climate+in+common+bean+photothermal+flowering+responses) |
| Kaaya et al. 2005, delayed maize harvest in Uganda | 10.1002/jsfa.2313 | Maturity-to-harvest gap | [Scholar](https://scholar.google.com/scholar?q=The+effect+of+delayed+harvest+on+moisture+content+insect+damage+moulds+and+aflatoxin+contamination+of+maize+in+Mayuge+district+of+Uganda) |
| Grassini et al. 2015, GYGA data requirements | 10.1016/j.fcr.2015.03.004 | GYGA sowing and cultivar protocol (ND licence) | [Scholar](https://scholar.google.com/scholar?q=How+good+is+good+enough+Data+requirements+for+reliable+crop+yield+simulations+and+yield-gap+analysis) |
| Liebmann et al. 2012, onset in Africa | 10.1175/JCLI-D-11-00157.1 | The other cumulative onset method | [Scholar](https://scholar.google.com/scholar?q=Seasonality+of+African+precipitation+from+1996+to+2009) |

## References

Each DOI was checked on Crossref (or DataCite for datasets) on 8 Dec 2026: it resolves and the title and authors match. "Read" says what was read for this note, by this session or its research agents. "Licence" is the publisher's licence as shown on Crossref; "closed" means none shown. Papers under ND licences are cited for what they are, not for numbers.

**Onset and sowing**

- Dunning CM, Black ECL, Allan RP (2016). The onset and cessation of seasonal rainfall over Africa. *JGR Atmospheres* 121: 11405–11424. <https://doi.org/10.1002/2016JD025428> CC BY 4.0. Read in full for decision 0011.
- Fitzpatrick RGJ, Bain CL, Knippertz P, Marsham JH and others (2015). The West African monsoon onset: a concise comparison of definitions. *Journal of Climate* 28: 8673–8694. <https://doi.org/10.1175/JCLI-D-15-0265.1> CC BY 4.0. Read: full text.
- Joseph JE, Akinseye FM, Worou ON, Faye A and others (2023). Assessment of the relations between crop yield variability and the onset and intensity of the West African monsoon. *Agricultural and Forest Meteorology* 333: 109431. <https://doi.org/10.1016/j.agrformet.2023.109431> Licence not shown on Crossref. Read: full text.
- Kim Taveras I (2025). *Shifting seasons* (job market paper, 24 Nov 2025, author's copy). No DOI. Read: full text.
- Krell N, Davenport F, Harrison L, Turner W and others (2022). Using real-time mobile phone data to characterize the relationships between small-scale farmers' planting dates and socio-environmental factors. *Climate Risk Management* 35: 100396. <https://doi.org/10.1016/j.crm.2022.100396> CC BY 4.0. Read: abstract.
- Lala J, Yang M, Wang G, Block P (2021). Utilizing rainy season onset predictions to enhance maize yields in Ethiopia. *Environmental Research Letters* 16: 054035. <https://doi.org/10.1088/1748-9326/abf9c9> CC BY 4.0. Read: full text.
- Marteau R, Sultan B, Moron V, Alhassane A and others (2011). The onset of the rainy season and farmers' sowing strategy for pearl millet cultivation in Southwest Niger. *Agricultural and Forest Meteorology* 151: 1356–1369. <https://doi.org/10.1016/j.agrformet.2011.05.018> Closed. Read: abstract.
- Ocen E, de Bie CAJM, Onyutha C (2021). Investigating false start of the main growing season: a case of Uganda in East Africa. *Heliyon* 7: e08428. <https://doi.org/10.1016/j.heliyon.2021.e08428> CC BY 4.0. Read: full text.
- Porkka M, Wang-Erlandsson L, Destouni G, Ekman AML and others (2021). Is wetter better? Exploring agriculturally-relevant rainfall characteristics over four decades in the Sahel. *Environmental Research Letters* 16: 035002. <https://doi.org/10.1088/1748-9326/abdd57> CC BY 4.0. Read: full text.
- Roy I, Mliwa M, Troccoli A (2024). Important drivers of East African monsoon variability and improving rainy season onset prediction. *Natural Hazards* 120: 429–445. <https://doi.org/10.1007/s11069-023-06223-3> CC BY 4.0. Read: full text.
- Scheuerer M, Bahaga TK, Segele ZT, Thorarinsdottir TL and others (2024). Probabilistic rainy season onset prediction over the greater Horn of Africa. *Climate Dynamics* 62: 3587–3604. <https://doi.org/10.1007/s00382-023-07085-y> CC BY 4.0. Read: abstract.
- Simelton E, Quinn CH, Batisani N, Dougill AJ and others (2013). Is rainfall really changing? Farmers' perceptions, meteorological data, and policy implications. *Climate and Development* 5: 123–138. <https://doi.org/10.1080/17565529.2012.751893> Closed. Read: full text.
- Sivakumar MVK (1988). Predicting rainy season potential from the onset of rains in southern Sahelian and Sudanian climatic zones of West Africa. *Agricultural and Forest Meteorology* 42: 295–305. <https://doi.org/10.1016/0168-1923(88)90039-1> Closed. Not read.
- Waldman KB, Vergopolan N, Attari SZ, Sheffield J and others (2019). Cognitive biases about climate variability in smallholder farming systems in Zambia. *Weather, Climate, and Society* 11: 369–383. <https://doi.org/10.1175/WCAS-D-18-0050.1> Closed. Read: full text.

**Cycle length, thermal time, photoperiod**

- Abate T, Fisher M, Abdoulaye T, Kassie GT and others (2017). Characteristics of maize cultivars in Africa: how modern are they and how many do smallholder farmers grow? *Agriculture & Food Security* 6: 30. <https://doi.org/10.1186/s40066-017-0108-6> CC BY 4.0. Read: full text.
- Abdulai AL, Kouressy M, Vaksmann M, Asch F and others (2012). Latitude and date of sowing influences phenology of photoperiod-sensitive sorghums. *Journal of Agronomy and Crop Science* 198: 340–348. <https://doi.org/10.1111/j.1439-037x.2012.00523.x> Closed. Read: abstract.
- Ausiku PA, Annandale JG, Steyn JM, Sanewe AJ (2022). Crop model parameterisation of three important pearl millet varieties for improved water use and yield estimation. *Plants* 11: 806. <https://doi.org/10.3390/plants11060806> CC BY 4.0. Read: partly.
- Clerget B, Dingkuhn M, Goze E, Rattunde HFW and others (2008). Variability of phyllochron, plastochron and rate of increase in height in photoperiod-sensitive sorghum varieties. *Annals of Botany* 101: 579–594. <https://doi.org/10.1093/aob/mcm327> Closed. Read: partly.
- Clerget B, Sidibe M, Bueno CS, Grenier C and others (2021). Crop photoperiodism model 2.0 for the flowering time of sorghum and rice. *Annals of Botany* 128: 97–113. <https://doi.org/10.1093/aob/mcab048> Closed. Read: partly.
- Diancoumba M, Kholová J, Adam M, Famanta M and others (2024). APSIM-based modeling approach to understand sorghum production environments in Mali. *Agronomy for Sustainable Development* 44: 25. <https://doi.org/10.1007/s13593-023-00909-5> CC BY 4.0. Read: full text.
- Haussmann BIG, Rattunde HF, Weltzien-Rattunde E, Traoré PSC and others (2012). Breeding strategies for adaptation of pearl millet and sorghum to climate variability and change in West Africa. *Journal of Agronomy and Crop Science* 198: 327–339. <https://doi.org/10.1111/j.1439-037x.2012.00526.x> Licence not shown as CC on Crossref. Read: full text.
- Kassam AH and others (1991). *Agro-ecological land resources assessment for agricultural development planning: a case study of Kenya*. World Soil Resources Report 71/4. FAO. No DOI. FAO publication; reuse terms pending. Read: Table A4.1.
- Kipkulei HK, Bellingrath-Kimura SD, Lana M, Ghazaryan G and others (2022). Assessment of maize yield response to agricultural management strategies using the DSSAT–CERES-Maize model in Trans Nzoia County in Kenya. *International Journal of Plant Production* 16: 557–577. <https://doi.org/10.1007/s42106-022-00220-5> CC BY 4.0. Read: full text.
- Kouadio L, Fraser K, Ibrahim A, Saito K and others (2025). Assessing yield stability of pearl millet and rice cropping systems across West Africa. *PLOS One* 20: e0317170. <https://doi.org/10.1371/journal.pone.0317170> CC BY 4.0. Read: partly.
- Kouressy M, Dingkuhn M, Vaksmann M, Heinemann AB (2008). Adaptation to diverse semi-arid environments of sorghum genotypes having different plant type and sensitivity to photoperiod. *Agricultural and Forest Meteorology* 148: 357–371. <https://doi.org/10.1016/j.agrformet.2007.09.009> Closed. Read: abstract.
- Minoli S, Egli DB, Rolinski S, Müller C (2019). Modelling cropping periods of grain crops at the global scale. *Global and Planetary Change* 174: 35–46. <https://doi.org/10.1016/j.gloplacha.2018.12.013> Closed (open copy at PIK). Read: full text.
- Minoli S, Jägermeyr J, Asseng S, Urfels A and others (2022). Global crop yields can be lifted by timely adaptation of growing periods to climate change. *Nature Communications* 13: 7079. <https://doi.org/10.1038/s41467-022-34411-5> CC BY 4.0. Read: full text.
- Qi A, Smithson JB, Summerfield RJ (1998). Adaptation to climate in common bean (*Phaseolus vulgaris* L.): photothermal flowering responses in the Eastern, Southern and Great Lakes regions of Africa. *Experimental Agriculture* 34: 153–170. <https://doi.org/10.1017/S0014479798002026> Closed. Read: abstract.
- Sanon M, Hoogenboom G, Traoré SB, Sarr B and others (2014). Photoperiod sensitivity of local millet and sorghum varieties in West Africa. *NJAS – Wageningen Journal of Life Sciences* 68: 29–39. <https://doi.org/10.1016/j.njas.2013.11.004> Closed. Read: abstract.
- Sissoko S and others (2018). Combined agronomic and climatic approaches for sorghum adaptation in Mali. *African Journal of Agricultural Research* 13: 1816–1827. <https://doi.org/10.5897/AJAR2018.13274> (Crossref lists given and family names in swapped fields.) Licence not shown on Crossref. Read: full text.
- Sultan B, Roudier P, Quirion P, Alhassane A and others (2013). Assessing climate change impacts on sorghum and millet yields in the Sudanian and Sahelian savannas of West Africa. *Environmental Research Letters* 8: 014040. <https://doi.org/10.1088/1748-9326/8/1/014040> CC BY-NC-SA 3.0. Read: full text.
- Tirfessa A, Getachew F, McLean G, van Oosterom E and others (2023). Modeling adaptation of sorghum in Ethiopia with APSIM. *Agronomy for Sustainable Development* 43: 15. <https://doi.org/10.1007/s13593-023-00869-w> CC BY 4.0. Read: full text.
- van Bussel LGJ, Stehfest E, Siebert S, Müller C and others (2015). Simulation of the phenological development of wheat and maize at the global scale. *Global Ecology and Biogeography* 24: 1018–1029. <https://doi.org/10.1111/geb.12351> Closed. Read: abstract.
- Waha K, van Bussel LGJ, Müller C, Bondeau A (2012). Climate-driven simulation of global crop sowing dates. *Global Ecology and Biogeography* 21: 247–259. <https://doi.org/10.1111/j.1466-8238.2011.00678.x> Read: full text (PIK copy).
- Waha K, Müller C, Bondeau A, Dietrich JP, Kurukulasuriya P, Heinke J, Lotze-Campen H (2013). Adaptation to climate change through the choice of cropping system and sowing date in sub-Saharan Africa. *Global Environmental Change* 23: 130–143. <https://doi.org/10.1016/j.gloenvcha.2012.11.001> Read: full text (PIK copy).
- Walker TS, Alwang J (eds) (2015). *Crop improvement, adoption, and impact of improved varieties in food crops in sub-Saharan Africa* (DIIVA). CABI. <https://doi.org/10.1079/9781780644011.0000> Closed. Read: chapter 7 tables (text copy).
- CIMMYT maize product catalogue, <https://maizecatalog.cimmyt.org/>. Web resource. Read: 241 product pages.

**Datasets, calendars and seasons**

- Alimagham S, van Loon MP, Ramirez-Villegas J, Berghuijs HNC and others (2024). Daily bias-corrected weather data and daily simulated growth data of maize, millet, sorghum, and wheat. *Data in Brief* 54: 110455. <https://doi.org/10.1016/j.dib.2024.110455> Article CC BY-NC-ND 4.0; dataset (Mendeley 10.17632/7s4frszjmz.2) CC BY 4.0 per the agent's reading. Read: full text.
- Becker-Reshef I, Barker B, Mobley K and others (2025). GEOGLAM Crop Monitor Sub-National Crop Calendars v1.3. Zenodo. <https://doi.org/10.5281/zenodo.15850408> CC BY 4.0. Read: readme; attribute table analysed.
- Elliott J, Müller C, Deryng D, Chryssanthacopoulos J and others (2015). The Global Gridded Crop Model Intercomparison: data and modeling protocols for Phase 1. *Geoscientific Model Development* 8: 261–277. <https://doi.org/10.5194/gmd-8-261-2015> CC BY 3.0. Read: full text.
- Grassini P, van Bussel LGJ, Van Wart J, Wolf J and others (2015). How good is good enough? Data requirements for reliable crop yield simulations and yield-gap analysis. *Field Crops Research* 177: 49–63. <https://doi.org/10.1016/j.fcr.2015.03.004> CC BY-NC-ND 4.0. Not read.
- Kaaya AN, Warren HL, Kyamanywa S, Kyamuhangire W (2005). The effect of delayed harvest on moisture content, insect damage, moulds and aflatoxin contamination of maize in Mayuge district of Uganda. *Journal of the Science of Food and Agriculture* 85: 2595–2599. <https://doi.org/10.1002/jsfa.2313> Closed. Read: abstract.
- Kombiok JM, Buah SSJ, Dzomeku IK, Abdulai H (2012). Sources of pod yield losses in groundnut in the Northern Savanna Zone of Ghana. *West African Journal of Applied Ecology* 20(2). No DOI found on Crossref. Read: full text.
- Laborte AG, Gutierrez MA, Balanza JG, Saito K and others (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4: 170074. <https://doi.org/10.1038/sdata.2017.74> CC BY 4.0; data CC0. Read: full text.
- Lee D, Anderson W, Chen X, Davenport F and others (2025). HarvestStat Africa – harmonized subnational crop statistics for sub-Saharan Africa. *Scientific Data* 12: 690. <https://doi.org/10.1038/s41597-025-05001-z> CC BY 4.0. Read: full text.
- Mori A, Doi Y, Iizumi T (2023). GCPE: the global dataset of crop phenological events for agricultural and earth system modeling. *Journal of Agricultural Meteorology* 79: 120–129. <https://doi.org/10.2480/agrmet.D-23-00004> Licence not shown on Crossref. Read: abstract.
- van Ittersum MK, van Bussel LGJ, Wolf J, Grassini P and others (2016). Can sub-Saharan Africa feed itself? *PNAS* 113: 14964–14969. <https://doi.org/10.1073/pnas.1610359113> Closed. Read: full text.
- Rezaei EE, Ghazaryan G, González J, Cornish N and others (2021). The use of remote sensing to derive maize sowing dates for large-scale crop yield simulations. *International Journal of Biometeorology* 65: 565–576. <https://doi.org/10.1007/s00484-020-02050-4> CC BY 4.0. Read: full text.
- Vintrou E, Bégué A, Baron C, Saad A and others (2014). A comparative study on satellite- and model-based crop phenology in West Africa. *Remote Sensing* 6: 1367–1389. <https://doi.org/10.3390/rs6021367> CC BY 3.0. Read: full text.
- Other web sources read as pages: FAO Crop Calendar tool and API; FAO Terms and Conditions and Statistical Database Terms of Use; FAO Hand-in-Hand data catalogue; JRC ASAP download page and admin-1 calendar files; World Bank data catalogue record 0066842; FEWS NET livelihoods API and attribution policy; USDA FAS IPAD calendars (archived copies); YPYGA protocol pages; UBOS Annual Agricultural Survey 2018; NISR Seasonal Agricultural Survey 2024; AGRHYMET PRESASS bulletin 04/2026; SARCOF-33 statement; Ghana Meteorological Agency 2025 booklet; ISIMIP crop calendar page; MODIS MCD12Q2 and VIIRS VNP22Q2 catalogue pages.

Research agents in this session read most of these and kept notes as they went. Where a publisher's PDF was cached by the fetch tool, they read that copy; no other PDFs were downloaded.
