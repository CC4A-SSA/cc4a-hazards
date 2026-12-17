# 0029 CC4A climate zones for Africa south of the Sahara

**Status:** Proposed, 15 Dec 2026; Pete's choices of 16 Dec 2026 below. Cycle lengths of the fixed-days crops use the warmth bands ("Switch to warmth"); the Hub record leads with the CC4A named zones, the Atlas zones beside them ("CC4A named zones"); the "humid" class stays as it is, its breadth noted as a known limit. Built and tested on Pete's approval of option a of [decision 0028](0028-cycle-length-zones.md) (typed in the CC4A orchestrator session, 15 Dec 2026: "make a subsession to do that work"). Every class break and choice below is **Pending expert review**. Worked out first in a separate working folder (the CC4A zones work, its decision 0001) and moved here as the `zones` stage on Pete's word (16 Dec 2026: "Move it after"). The warmth bands are defined once, in `cc4a_hazards.zones`, which the calendar also uses.

## Context

Pete asked for crop cycle lengths grouped "by some meaningful zone that can be generalized like aridity, AEZ, modality, altitude", rejected the HarvestChoice AEZ as "old and crude", and asked that a rebuilt layer be documented and published on the Climate Data Hub "if a substantial change vs previous edition" ([decision 0028](0028-cycle-length-zones.md)). For the cycle lengths of the fixed-days crops he chose Köppen–Geiger on 15 Dec 2026, after it beat the crop median by 2.5 days in the held-out test of decision 0028. This record defines CC4A's own zones, built from the pipeline's data, so that they can be tested in the same way and, if they differ enough from the earlier editions, published.

## Decision

### 1. Values per cell

From the pipeline's own data, cells of 0.05° (about 5 km), years **1991 to 2020** (the current WMO normal period):

| Value | How | Source |
|---|---|---|
| Growing degree days above 0 °C a year (GDD) | Sum of daily degree days, one sine wave a day between the corrected minimum and maximum ([decision 0015](0015-degree-days.md)) | CHIRTS-ERA5, maximum and minimum corrected by their own offsets ([decisions 0010](0010-correcting-the-temperature-level.md) and [0027](0027-minimum-temperature-offset.md)) |
| Aridity index | Yearly rainfall over yearly reference evapotranspiration by Hargreaves and Samani (1985), from the dekadal means of the corrected maximum and minimum and the extraterrestrial radiation of FAO-56 | CHIRPS v3; CHIRTS-ERA5 |
| Temperature seasonality | Standard deviation (n − 1) of the twelve monthly mean temperatures, °C | CHIRTS-ERA5, corrected |
| Length of growing period (LGP) | FAO definition (TAC annex, below): days when actual evapotranspiration is at least half the reference, including the time to use up to 100 mm of stored soil water, excluding days with mean temperature below 5 °C. Run dekad by dekad as a 100 mm bucket over each year, first year repeated to spin up, then averaged | CHIRPS v3; CHIRTS-ERA5 |
| Mean temperature of the growing period | Over the dekads counted in the LGP | CHIRTS-ERA5 |
| Coldest month at sea level | Coldest monthly mean plus 0.55 °C per 100 m of cell height | CHIRTS-ERA5; ETOPO 2022 |
| Rainy seasons (modality) | The `onset` regime: 0 dry, 1 one season, 2 two; two where the second harmonic of the mean annual cycle of daily rainfall exceeds the first (Dunning et al. 2016, who build on Liebmann et al. 2012, not checked here) | CHIRPS v3, over the run's years 1991 to 2024 |
| Height | Mean of the 1′ ETOPO 2022 pixels in the cell | ETOPO 2022 |

Each climatology is built per dekad of the year as the mean daily value over all valid days of the 30 years, times the dekad's mean length, so a missing day does not bias a total. Cells outside the countries of Africa south of the Sahara (GAUL 2024; Algeria, Egypt, Libya, Morocco, Tunisia and Western Sahara left out) or without rainfall data are no data. The box ends at 25° N (the Saharan north of Mauritania is outside it) and leaves out Cabo Verde, Mauritius, Réunion and the Seychelles.

### 2. Three zone schemes from those values

**a. The Global Yield Gap Atlas zones, rebuilt (`gyga`), the layer to publish.** The Atlas's climate zones (van Wart et al. 2013) combine GDD, aridity and seasonality. Its classes are fixed break values: GDD and aridity are each cut into ten classes holding 10 % of the world's cells where the major food crops cover more than 0.5 % of the cell, and seasonality into three ranges (GYGA climate-zones page). The same break values are used here, so a CC4A zone code means what the Atlas's does, and the two can be compared cell by cell:

| Class | GDD, °C d | Aridity index | Seasonality, °C |
|---|---|---|---|
| 1 | ≤ 2670 | ≤ 0.2695 | ≤ 3.832 |
| 2 | 2671–3169 | 0.2696–0.3893 | 3.833–8.355 |
| 3 | 3170–3791 | 0.3894–0.4791 | > 8.355 |
| 4 | 3792–4829 | 0.4792–0.5689 | |
| 5 | 4830–5949 | 0.5690–0.6588 | |
| 6 | 5950–7111 | 0.6589–0.7785 | |
| 7 | 7112–8564 | 0.7786–0.8685 | |
| 8 | 8565–9311 | 0.8686–1.0181 | |
| 9 | 9312–9850 | 1.0182–1.2876 | |
| 10 | > 9850 | > 1.2876 | |

Code = GDD class × 1000 + (aridity class − 1) × 100 + seasonality class, as the Atlas writes it (for example 7302). Seasonality breaks are the Atlas's WorldClim Bio4 values (3832 and 8355, the standard deviation of monthly means in tenths of a degree, times 100), so 3.832 and 8.355 °C.

**b. A coarse CC4A zone for the trial medians (`cc4a32`).** The 10-and-3 rule (a zone's median used only with at least 10 season-sites from at least 3 datasets) leaves room for few zones. Three axes, at most 32 zones:

- **Thermal, four bands** of GDD expressed as a mean daily temperature (GDD / 365.25): below 15 °C, 15 to 20, 20 to 25, above 25. The 20 °C break is FAO's line between warm and cool tropics, 15 °C its line between cool and moderately cool (TAC annex); 25 °C is CC4A's own, to split the hot lowlands (Sahel, coastal and lake lowlands) from the warm plateaus.
- **Moisture, four classes** of the aridity index after UNEP (as tabulated by Zomer et al. 2022): arid below 0.2 (hyper-arid, below 0.03, merged in: no crops), semi-arid 0.2 to 0.5, dry sub-humid 0.5 to 0.65, humid above 0.65.
- **Rainy seasons, two**: two seasons, or one (dry cells counted as one).

Code = thermal × 100 + moisture × 10 + seasons (for example 322: warm, semi-arid, two seasons).

**c. The FAO agro-ecological zones in HarvestChoice's eight-class form (`aez_fao`), for the comparison with the earlier edition.** HarvestChoice's description says only that its zones follow the FAO/IIASA method (HarvestChoice and IFPRI 2015). The FAO/TAC definitions are used: moisture by LGP, arid below 75 days, semi-arid 75 to 180, sub-humid 180 to 270, humid above 270; warm where the growing period's mean temperature is above 20 °C, cool (tropical highland) from 5 to 20 °C; subtropics where one or more months, corrected to sea level, are below 18 °C. Values as HarvestChoice's plus 1: 1 to 4 warm humid to warm arid, 5 subtropical, 6 to 9 cool humid to cool arid.

### 3. Altitude is published, not a class axis

The temperatures are corrected cell by cell with height among the covariates ([decisions 0010](0010-correcting-the-temperature-level.md) and [0027](0027-minimum-temperature-offset.md)), so GDD already carries altitude: a highland cell falls in a cooler band by its own temperature, not by a fixed height. A height class on top would count altitude twice. Height is published beside the zones as a layer of its own, for users who group by it.

### 4. Tests

1. **Cycle lengths**, as in decision 0028: the held-out test at the 11,196 season-sites (`scripts/zone_schemes.py`, `held_out`, unchanged), each dataset estimated from the others with the 10-and-3 rule, against the crop median and Köppen–Geiger.
2. **Substantial change against the earlier editions** (HarvestChoice AEZ8 r2.0 and GAEZ v5 AEZ33), proposed in decision 0028 and accepted by Pete on 16 Dec 2026 ("Accept"): substantial if at least 10 % of the crop area of sub-Saharan Africa (MapSPAM 2020 physical area) changes class, or any class gains or loses at least 25 % of its area. Compared like for like: `aez_fao` against HarvestChoice AEZ8; GAEZ v5 thermal and moisture against `thermal_moisture` only as a cross-tabulation (different classes).

## Results (15 Dec 2026)

Built Africa-wide (`runs/ssa-zones.yaml`) on this repository at commit dc27090d (the offset stages skip cells with temperature but no rainfall), with the values and classes first worked out by scripts and then rebuilt by the `zones` stage (identical values, *Rerun*). 804,222 cells; 218.3 Mha of MapSPAM 2020 crop area (physical area, 42 crops) on them. Rerun commands under *Rerun*.

**The layer.** Over Africa south of the Sahara, by share of cells / of crop area:

| | Values |
|---|---|
| GDD, 5th / 50th / 95th percentile | 6,928 / 9,500 / 10,795 °C d |
| Aridity index | 0.01 / 0.44 / 1.22 |
| Seasonality | 0.57 / 2.3 / 6.4 °C |
| Growing period | 0 / 139 / 321 days |
| Atlas GDD classes 9 and 10 (above 9,312 °C d) | 56 % of cells, 64 % of crop area; class 10 alone 40 % / 51 % |
| Atlas seasonality class 1 | 72 % / 97 % |
| Atlas zones | 115 present; 29 hold at least 1 % of crop area |
| CC4A warmth bands (<15, 15–20, 20–25, ≥25 °C) | 0 / 7 / 32 / 60 % of cells; 0 / 9 / 24 / 67 % of crop area |
| Two rainy seasons | 11 % / 9 % |

The Atlas's limits were set on the world's cropland, so most of Africa's cropland falls in its warmest degree-day class and lowest seasonality class: at Africa's warm end the published layer separates places by dryness only.

**Check of the aridity index** against the Global Aridity Index v3.1 (Zomer et al. 2022; Penman–Monteith on WorldClim, 1970–2000) at the 5,820 distinct cells of the trial sites: rank correlation 0.93, median ratio 1.02, same UNEP class at 79 %.

**Test 1, cycle lengths.** The held-out test of [decision 0028](0028-cycle-length-zones.md) at 11,138 season-sites (11,169 with all published layers, of which 31 fall on cells without a CC4A value). Mean absolute error in days, each dataset estimated from the other datasets with the 10-and-3 rule:

| Scheme | All crops | Fixed-days crops (cowpea, groundnut, soybean, rice) | Fell back to the crop median, fixed-days |
|---|---|---|---|
| Crop median | 24.6 | 30.7 | — |
| Köppen–Geiger (Pete's choice, 15 Dec) | 23.2 | 27.5 | 17 % |
| GAEZ v5 AEZ33 | 24.9 | 28.9 | 24 % |
| Atlas zones, rebuilt (`gyga`) | 23.4 | 28.7 | 80 % |
| FAO eight classes (`aez_fao`) | 23.3 | 30.2 | 4 % |
| Coarse CC4A zone (`cc4a32`) | 22.0 | 24.3 | 37 % |
| Warmth × moisture (`thermal_moisture`) | 20.3 | 24.0 | 23 % |
| **Warmth bands alone (`thermal4`)** | **18.7** | **21.0** | 1 % |
| Rainy seasons alone | 23.9 | 29.9 | 0 % |
| Köppen × rainy seasons | 22.6 | 25.0 | 18 % |

By crop (crop median → Köppen → warmth bands): cowpea 45.6 → 37.0 → 19.8; maize 20.9 → 21.0 → 15.6; common bean 18.1 → 16.6 → 14.4; groundnut 23.7 → 24.1 → 23.1; soybean 18.8 → 18.5 → 20.2; rice 17.5 → 17.3 → 17.5; sorghum 16.8 → 15.3 → 14.5; cassava 18.7 in all.

- **Warmth alone carries cycle length best**, and adding dryness or rainy seasons makes it worse: each split thins the zones, and dryness says little about how fast a crop develops.
- **Cowpea is most of the gain, and one dataset is most of cowpea**: a Nigerian dataset (doi:10.5281/zenodo.18353694) holds 1,221 of 1,397 cowpea season-sites, median 76 days, in the hot band. The other hot-band datasets agree with it (Ghana 71 days, Niger 74, IITA Ibadan 77); the cooler bands' datasets run 120 to 126 days (Zimbabwe, Kenya). The split is agronomic (development speeds up with warmth), not an artefact of one dataset.
- **Robustness** (`scripts/zone_test_robust.py`): moving all three band edges by −1 or +1 °C gives 19.5 and 19.4 days over all crops, 21.9 and 21.0 for the fixed-days crops. Counting every dataset once instead of every season-site, for the fixed-days crops: crop median 57.3, Köppen 56.2, warmth bands 51.8 days (the dataset-weighted errors are large because many datasets are small and unusual).
- **Soybean gets worse** with warmth bands (18.8 → 20.2); groundnut and rice hardly change.
- **The Atlas zones fall back for 80 %** of fixed-days season-sites: 115 zones are too many for the 10-and-3 rule.

**Test 2, substantial change** (accepted by Pete, 15–16 Dec: "Accept"). By crop area, `aez_fao` against HarvestChoice AEZ8 r2.0:

| Class | HarvestChoice, Mha | CC4A, Mha | Change, crop area | Change, land |
|---|---|---|---|---|
| Warm humid | 31.2 | 38.3 | +23 % | +2 % |
| Warm sub-humid | 78.7 | 78.2 | −1 % | −2 % |
| Warm semi-arid | 65.6 | 75.7 | +16 % | +20 % |
| Warm arid | 2.9 | 8.7 | +205 % | +26 % |
| Subtropical | 5.0 | 2.0 | −59 % | −41 % |
| Cool humid | 7.8 | 3.5 | −55 % | −50 % |
| Cool sub-humid | 17.4 | 7.6 | −56 % | −70 % |
| Cool semi-arid | 9.7 | 4.1 | −57 % | −79 % |
| Cool arid | 0.1 | 0.0 | −100 % | −94 % |

- **Substantial by both parts of the test**: 29.2 % of crop area changes class (25.8 % of land), and five classes move by more than 25 %.
- **Against GAEZ v5** (AEZ33 put in the same classes where it can be: 72 % of crop area; soil, terrain, irrigated and built-up classes left out): 23.6 % of crop area changes class. HarvestChoice and GAEZ v5 themselves differ on 34.6 % of it, so CC4A sits nearer to GAEZ v5 than the two earlier editions sit to each other.
- **Most of the change is the cool highlands shrinking** by about 55 % of their crop area, into warm classes. The highland cores agree (Addis Ababa, Nakuru, the Arsi highlands and Mbulu are cool in both); the edges move. Part of this is 1991–2020 being warmer than the older climate HarvestChoice used, and part is definition: HarvestChoice publishes no rule for its warm–cool split, so ours (growing-period mean above 20 °C, FAO/TAC) may not be theirs.
- **By country** the largest changes are in Tanzania (62 % of crop area), South Africa (55 %), Ethiopia (53 %), Mozambique (48 %) and Niger (41 %); Nigeria 15 %, Mali 10 % (`data/zones/change/countries.csv`).

## Which layer leads the Hub record: comparison (16 Dec 2026)

Pete, 16 Dec 2026, on the lead layer: "can we run and record a comparison of the two first?" Pete chose the warmth bands for the fixed-days crops' cycle lengths the same day ("Switch to warmth"); this comparison is about the general-purpose layer. The two candidates are the rebuilt Atlas zones (`gyga`, 10 × 10 × 3 classes) and the CC4A named zones (`cc4a32`: warmth 4 × dryness 4 × rainy seasons 2). Script `compare_layers.py`; crop area MapSPAM 2020, 218.3 Mha on 804,222 cells.

| Measure | Atlas zones rebuilt | CC4A 32 zones |
|---|---|---|
| Zones present / holding at least 1 % of crop area | 115 / 29 | 31 / 12 |
| Zones holding 50 / 80 / 90 % of crop area | 10 / 24 / 34 | 3 / 6 / 9 |
| Effective number of zones (exp of entropy of crop shares) | 37.2 | 9.0 |
| Largest zone's share of crop area | 7.9 % (10501) | 30.9 % (hot, humid, one season) |
| Share of crop-weighted variance between zones: degree days / aridity / growing period | 0.96 / 0.92 / 0.86 | 0.90 / 0.55 / 0.75 |
| Mean standard deviation within a zone: degree days / aridity / growing period | 232 °C d / 0.06 / 25 days | 377 °C d / 0.21 / 34 days |
| Crop area changing zone when limits move: warmth −1 / +1 °C | 24 % / 43 % | 9 % / 11 % |
| … dryness and seasonality limits −10 / +10 % | 57 % / 49 % | 14 % / 16 % |
| … rainy-season threshold 0.9 / 1.1 | — | 2 % / 1 % |
| Cells differing from a neighbour (patchiness) | 26 % | 13 % |
| Cycle length, held-out error, all / fixed-days crops (days) | 23.4 / 28.7 | 22.0 / 24.3 |
| … fixed-days season-sites falling back to the crop median | 80 % | 37 % |
| … share of variance of log cycle length between zones (zones with 10+ season-sites) | 0.25 | 0.21 |
| Crop-zone pairs passing 10-and-3 / season-sites in them | 73 of 349 / 51 % | 51 of 153 / 67 % |
| Class names a Hub user can read | Codes such as 10501 (degree-day class 10, aridity class 6, seasonality class 1); the class limits must be looked up | "Hot (25 °C and above), humid, one rainy season" |
| Comparable with other maps | The Atlas's zones worldwide, code for code | FAO's warm/cool and UNEP's aridity terms; no other map uses this exact set |

The ten largest CC4A zones by crop area: hot humid one season 30.9 %, hot semi-arid 17.6 %, hot dry sub-humid 11.6 %, warm humid 11.3 %, warm dry sub-humid 4.6 %, moderately cool humid 4.4 %, warm semi-arid 3.7 %, warm humid two seasons 3.3 %, hot arid 3.2 %, hot humid two seasons 3.1 %. The Atlas zones' five largest all sit in its warmest degree-day class (10501, 10001, 10101, 10401, 10301; 5 to 8 % each), split by aridity only.

- **The Atlas zones are more uniform inside**, as 115 zones should be: within a zone aridity varies by 0.06 against 0.21.
- **The CC4A zones are steadier and simpler**: a 1 °C or 10 % move of the limits moves 9 to 16 % of crop area to another zone, against 24 to 57 %; half as patchy; three zones hold half the cropland; each has a name.
- **For carrying results between places, the CC4A zones do better** on the one test we have (cycle length), mainly because more of the trial data falls in zones big enough to use.
- **The CC4A "humid" class is broad.** UNEP's humid (aridity index 0.65 and above) takes in the moist savannas as well as the forest belt, so "hot, humid, one rainy season" holds 31 % of the cropland. A split at 1.0 would separate them; it is not part of the class limits set before the tests.
- **Not measured:** yield within zones (no yield layer on this grid), and whether a cell's zone holds between 1991–2005 and 2006–2020.

## Why

- **The Atlas zones are the published standard for transferring crop results between similar places** (van Wart et al. 2013; van Bussel et al. 2015, who found yield potentials vary little within a zone except in semi-arid ones), and they are used in Africa to extend trial results (Andrade et al. 2019, technology extrapolation domains on maize trials in Ethiopia, Nigeria and Tanzania; Rattalino Edreira et al. 2018). Using their break values keeps CC4A's zones comparable with theirs.
- **What is new is the data**: 1991 to 2020 in place of 1961 to 1990 (GDD) and 1950 to 2000 (seasonality, aridity), 5 km in place of 10 km, CHIRPS v3 and temperatures corrected against stations in place of CRU and WorldClim, plus rainy seasons and a growing period on the same data as the hazard layers.
- **The coarse zone uses breaks a reader can name** (FAO's 15 and 20 °C, UNEP's aridity classes, one or two seasons) because the test of decision 0028 showed that finer schemes fall back to the crop median for most season-sites.

## Consequences and limits

- **Hargreaves is not Penman–Monteith.** It uses temperature and radiation only, with no wind or humidity; calibration against Penman–Monteith improves it in northern Nigeria (Ogunrinde et al. 2021) and its error grows with wind in West Africa (Kra 2014). The Atlas's own aridity index rests on a modified Hargreaves equation too (Zomer et al. 2022, on version 1 of the CGIAR-CSI database), so the comparison stays fair; the moisture classes are a relative ranking, not a water balance of a crop.
- **GDD here is daily, the Atlas's monthly** (from monthly means after Licker et al. 2010). Above base 0 °C the two differ only where days fall below 0 °C, which in Africa south of the Sahara is the highest mountains.
- **The growing period is a 100 mm bucket on Hargreaves**, not GAEZ's soil-specific water balance; soils are left out on purpose (decision 0028 found GAEZ v5 classes mixing in soil and land cover).
- **The 0.55 °C per 100 m lapse rate** for the subtropics test is a standard value, CC4A's choice.
- **Rainy seasons** use the run's years 1991 to 2024, the climate values 1991 to 2020.
- **Coastal and lake-shore minimum** ([decision 0025](0025-minimum-near-water-flag.md)) feeds into seasonality and GDD there.

## Rerun

With `export CC4A_HAZARDS_DATA=<data root>`. Inputs under the data root, never in git: the pooled season-sites with the published layers (`zones/layers/site_layers.csv`, from `scripts/zone_layers_test.py`, decision 0028; internal ERA rows); HarvestChoice AEZ8 r2.0 (`AEZ8_CLAS--SSA.tif` from the TIF zip of doi:10.7910/DVN/M7XIUB); GAEZ v5 AEZ33; MapSPAM 2020 SSA physical area (`spam_phys-area_ha_all.tif`, Adaptation Atlas S3, `analysis-ready/variable=phys-area_ha`); and FAO GAUL 2024 units with an `iso3` field (the Adaptation Atlas's simplified second-level units).

```bash
uv run python scripts/zone_countries.py GAUL_UNITS runs/ssa-zones.yaml $CC4A_HAZARDS_DATA/inputs/zone_countries_ssa_0p05.npz
# put the printed SHA-256 in runs/ssa-zones.yaml under zone_countries
uv run cc4a-hazards zones runs/ssa-zones.yaml   # and the stages before it
ZONES=$CC4A_HAZARDS_DATA/ssa-zones/zones/<key>/zones.zarr
uv run python scripts/zone_test.py site_layers.csv $ZONES test
uv run python scripts/zone_test_robust.py test/site_zones.csv $ZONES test/robust.csv
uv run python scripts/mapspam_total.py spam_phys-area_ha_all.tif phys_area_total_ha.tif
uv run python scripts/change_test.py $ZONES AEZ8_CLAS--SSA.tif GAEZ-V5.AEZ33.tif phys_area_total_ha.tif change
uv run python scripts/compare_layers.py $ZONES phys_area_total_ha.tif test/site_zones.csv compare
uv run python scripts/export_layers.py $ZONES release/v2026.12
uv run python scripts/check_release.py release/v2026.12 phys_area_total_ha.tif
```

The npz is zipped with the time it was written, so a remade one has a new SHA-256: pin the one the run used. The `zones` stage classes values before they are stored as 32-bit floats; the first worked-out version classed the stored values, and seven of 804,222 cells that lie within that rounding of a class limit (degree days of exactly 9,850, growing periods of exactly 75 or 180 days) differ between the two. The stage's are the ones published.

## References

DOIs checked on Crossref (DataCite for ETOPO) on 15 Dec 2026. "Read" says what was read.

- van Wart, J. and others (2013). Use of agro-climatic zones to upscale simulated crop yield potential. *Field Crops Research* 143, 44–55. doi:10.1016/j.fcr.2012.11.023. Abstract read (OpenAlex); full text not read (publisher blocked).
- Global Yield Gap Atlas, climate zones page, <https://yieldgap.com/pages/main.xhtml?view=climate_zones>, read 15 Dec 2026: variables, sources, class rule and break values.
- van Bussel, L. G. J. and others (2015). From field to atlas: upscaling of location-specific yield gap estimates. *Field Crops Research* 177, 98–108. doi:10.1016/j.fcr.2015.03.005. Abstract read.
- Andrade, J. F. and others (2019). A spatial framework for ex-ante impact assessment of agricultural technologies. *Global Food Security* 20, 72–81. doi:10.1016/j.gfs.2018.12.006. Abstract read.
- Rattalino Edreira, J. I. and others (2018). Beyond the plot: technology extrapolation domains for scaling out agronomic science. *Environmental Research Letters* 13, 054027. doi:10.1088/1748-9326/aac092. Abstract read.
- Hargreaves, G. H. and Samani, Z. A. (1985). Reference crop evapotranspiration from temperature. *Applied Engineering in Agriculture* 1, 96–99. doi:10.13031/2013.26773. Metadata checked; not read.
- Ogunrinde, A. T. and others (2021). Spatio-temporal calibration of Hargreaves–Samani model in the Northern Region of Nigeria. *Theoretical and Applied Climatology* 147, 1213–1228. doi:10.1007/s00704-021-03897-2. Abstract read.
- Kra, E. Y. (2014). FAO-56 Penman-Monteith daily ETo from linear regression calibrated Hargreaves equation with wind terms in tropics with limited data. *International Journal of Agronomy* 2014, 402809. doi:10.1155/2014/402809. Abstract read.
- Zomer, R. J., Xu, J. and Trabucco, A. (2022). Version 3 of the Global Aridity Index and Potential Evapotranspiration Database. *Scientific Data* 9, 409. doi:10.1038/s41597-022-01493-1. Full text read (UNEP classes; hyper-arid below 0.03; version 1 used a modified Hargreaves equation).
- TAC/CGIAR. Annex I. Agroecological zones framework and database for the review of CGIAR priorities and strategies. FAO, <https://www.fao.org/4/x5756e/x5756e0j.htm>, read 15 Dec 2026 (LGP definition, moisture regimes, warm and cool, tropics and subtropics). No DOI; no year or authors on the page.
- FAO and IIASA (2021). *Global Agro-ecological Zones version 4 (GAEZ v4): model documentation*. doi:10.4060/cb4744en. Not read (PDF only).
- Dunning, C. M., Black, E. C. L. and Allan, R. P. (2016). The onset and cessation of seasonal rainfall over Africa. *Journal of Geophysical Research: Atmospheres* 121(19). doi:10.1002/2016JD025428. Abstract read; the harmonic-ratio rule read from the first author's description of the method (<https://socialmetwork.blog/2017/04/27/the-onset-and-end-of-wet-seasons-over-africa/>), as implemented in `cc4a-hazards` decision 0011.
- HarvestChoice and International Food Policy Research Institute (2015). Agro-Ecological Zones for Africa South of the Sahara, version 3.1 (files r2.0). Harvard Dataverse, CC0. doi:10.7910/DVN/M7XIUB. Dataverse description and the files' README read.
- NOAA National Centers for Environmental Information (2022). ETOPO 2022 15 Arc-Second Global Relief Model. doi:10.25921/fd45-gt74. DataCite record read. (The pipeline reads its 1′ version.)
- Licker, R. and others (2010), cited by the Atlas page for its GDD; not checked here.
