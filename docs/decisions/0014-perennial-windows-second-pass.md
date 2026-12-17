# 0014 Hazard windows for perennial and multi-year crops, second pass

**Status:** Accepted as working defaults, 9 Dec 2026. Pete accepted the changes of the second research pass. This record supersedes [decision 0012](0012-perennial-windows.md) in full: the table below is the complete set of defaults the `calendar` stage starts from. Every window, threshold and weight is **Pending expert review**, and any of them may be replaced by a later record. Not built. On 13 Dec 2026 Pete endorsed the arabica rule for northern Tanzania (main flowering window triggered by the second season) as a working default ("otherwise endorse all"), confirmed that perennials such as coffee, tea and sugarcane keep windows of their own, and placed cassava with the annual crops: its window starts at the annual sowing date ([decision 0024](0024-one-sowing-date-for-annual-crops.md)).

## Context

Decision 0012 took the windows of the first research pass as working defaults. Pete then asked for a deeper pass. It collected zone calendars for arabica, searched for harvest shares, traced each heat threshold back to its source, and had a fresh reader check fifteen claims against the sources. The evidence, the numbers quoted here and the list of what changed are in [Hazard windows for perennial and multi-year crops](../research/perennial-windows.md), sections "Verification in the second pass" and "Changes in the second pass".

Three things did not stand up:

- **Most heat thresholds.** Cocoa's 32 °C is the ordinary dry-season maximum in Ghana, and days above it added nothing to the Ghana yield model (Albright et al. 2026). Kenyan tea's 27 °C was set by growers, sits inside the range where shoots grow fastest, and highland yield rises with warmth (Squire et al. 1993). Banana's 30 °C optimum is a fit to annual means at the edge of the data (Varma and Bebber 2019). Cassava's 37 °C is a soil-temperature limit for the sprouting of cuttings (Keating and Evenson 1979, traced through Santanoo et al. 2022). Sugarcane's 38 °C is an industry count without a controlled basis.
- **The arabica zone list.** It named three zones. The zone calendars show more areas where the main flowering follows the second season.
- **The cocoa heavy-rain flag.** In Albright et al. (2026) the heavy-rain term was significant only with TAMSAT rainfall, not with CHIRPS, the pipeline's rainfall.

## Decision

**Base rule.** As in decision 0012: each crop gets a drought window and, where the evidence supports one, a heat index, written in terms of the rainfall onset and cessation of the `onset` stage ([decision 0011](0011-season-starts.md)). S1 is the first season, S2 the season that starts between 31 May and 27 October. A crop year is 12 months from the onset that starts the crop's cycle. Where no onset is found, the fixed months in the research note are the fallback.

**A window that depends on which season triggers flowering is defined by the dry spell that season ends, not by the S1 or S2 label.** In southern Africa the single onset falls close to the 27 October line and may be labelled S2.

| Crop | Drought window | Pipeline mapping | Heat | Weights |
|---|---|---|---|---|
| Arabica coffee | Flowering to end of bean filling, about 200 days | Main-season onset + 200 d. Where both flowerings count (central Kenya; Uganda's Elgon, West Nile and western zones), a second window from the other season's onset + 200 d. Irrigated estates (Zimbabwe, Zambia, southern Malawi): not applicable | Main-season onset + 240 d, or + 270 d above about 1600 m: season mean Tmax above 29.5 °C. Crop-year mean Tmin as a continuous index, with no threshold | Kenya: main 0.6, early 0.4. Uganda: 0.6 and 0.4, placeholder |
| Robusta coffee | Each cycle, flowering to harvest, about 240 days | Onset S1 + 240 d and onset S2 + 240 d. West and Central Africa: one window from onset S1, flagged `perennial_default` | Same windows: mean temperature above 28 °C | Uganda: 0.5 and 0.5 |
| Cocoa | Main dry season of the current crop year | Cessation S2 to onset S1 of the next year (one season: cessation to next onset) | Not scored | None needed |
| Tea, two seasons (Kenya; by analogy Rwanda, Burundi, Uganda) | Main dry season into the start of the long rains | Cessation S2 to onset S1 + 30 d | Not scored | |
| Tea, one season (Malawi, southern Tanzania) | Late dry season and early rains | From mean temperature back above about 13 °C to onset S1 + 30 d | Whole year: flag for heatwaves of 5 days or more with Tmax above 35 °C, labelled as a grower threshold that is not yield-tested | |
| Banana and plantain | Trailing 12 months; lowest 6-month total as an optional sub-index | Crop year from onset S1, or calendar year | Not scored | |
| Cassava | About months 1 to 8 after planting | Onset S1 + 30 d to onset S1 + 240 d (S2 too where cassava is planted then) | Not scored | |
| Sugarcane, rain-fed | South-east: wet season before the crush. Two-season and equatorial areas (western Kenya, Uganda, Cameroon): crop year | Onset S1 to cessation S1; onset S1 + 365 d | Not scored: heat and drought cannot be told apart | |
| Sugarcane, irrigated | Not applicable where the irrigated share is 0.8 or more; below that, scored on the rain-fed share | Irrigation layer, below | Hot season (October to March south of the equator; March to June on the northern estates): days Tmax at or above 40 °C | |
| Oil palm, coconut | Dry-season deficit, applied to yield one and two years later (coconut: one year) | Cessation to next onset S1, flagged `perennial_lagged` | None | |
| Rubber | Same-year dry season | Cessation to onset S1 + 60 d. Low confidence | None | |
| Cashew | Last 6 weeks of the rains | Cessation − 42 d to cessation. Low confidence | Cessation + 60 d to + 150 d: days Tmax at or above 39 °C. Low confidence | |
| Mango, citrus, temperate fruit | Crop year, flagged `perennial_default` | Citrus and temperate fruit also carry an irrigated flag | None | |

**Arabica main season.** The main season is the one whose onset ends the longest dry spell of the climatological year. Exception: where the other dry spell is also at least two months long and the rains after it are at least 1.3 times larger, that larger season carries the main crop (central Kenya and Upper Embu). The zone table in the research note overrides the rule where the two disagree; northern Tanzania is set to S2 from the table. Where there is no dry season (Ituri, North Kivu), both onsets are weighted equally over a crop year.

**Irrigation layer.** The irrigated share of each crop and cell is the irrigated physical area over the total physical area in MapSPAM 2020, the release the project already uses. Drought is not applied at a share of 0.8 or more.

**Dropped from decision 0012:** heat for cocoa (days Tmax above 32 °C), Kenyan tea (heatwaves above 27 to 30 °C), banana (mean against 30 °C) and cassava (days Tmax above 37 °C); the cocoa heavy-rain flag; the arabica threshold of crop-year Tmin above 16 °C; robusta Tmin above 18.6 °C as a scored index; sugarcane heat at 38 °C and on rain-fed cane.

**Sensitivity runs.** Cocoa: the previous year's dry season, and days Tmax above 35 °C. Cassava: onset + 150 d, and months 6 to 10. Sugarcane: heat at 38 °C. Robusta: Tmin above 18.6 °C. Arabica: rain days in the two to three months before the triggering onset. Cassava: days Tmax at or above 37 °C in the 30 days after onset, as an establishment flag.

**Waiting for a humidity or water-balance source,** and not computed until one is chosen: arabica season mean VPD above 0.82 kPa; tea days with a maximum VPD above 2.3 kPa, as a dry-air index apart from heat; tea soil water deficit. Rain or Tmax stands in. Tea's cold index stays outside heat and drought, as in decision 0012.

## Why

- **A heat index needs a source that tests heat.** The dropped thresholds came from growers, annual-mean fits or a different process. Scoring them would add tiers that no yield study supports. Where controlled studies exist (sugarcane: photosynthesis markedly inhibited only above about 40 °C), the threshold follows them.
- **The arabica rule was tested.** Against zone calendars, the longest-dry-spell rule picked the right season in 18 of the 21 East African zones where it gives an answer, and in 5 of 5 elsewhere. Central Kenya, the main failure, is fixed by the larger-rains exception.
- **The tea window follows the one study that compared windows.** January to April was the best window for Kenyan tea (Rigden et al. 2020), which runs past the long-rains onset.
- **Irrigated cane is not rain-fed cane.** Drought on rainfall says nothing about a crop that is watered, and heat can only be separated from drought where water is supplied.
- **Oil palm and coconut respond late.** Drought cuts yield through flower sex and abortion one to three years before harvest, so a same-year window cannot hold the effect.

## Consequences

- **Fewer heat indices.** Cocoa, Kenyan tea, banana, cassava and rain-fed sugarcane carry drought only.
- **The `calendar` stage needs:** the monthly climatology of rainfall per cell for the arabica rule; the arabica zone table as an override; an altitude layer for the 1600 m split; the MapSPAM irrigated share; and a way to apply a hazard to a later year (`perennial_lagged`).
- **The weights are thin.** Kenya's 0.6 and 0.4 rest on one year of auction sales and one estate; Uganda's robusta weights on five years of national exports, not regional production.
- **Decision 0012** is superseded. Its "Not decided" item 3 (the irrigation layer) is closed by this record; items 1 and 2 are narrowed.

## Not decided

1. Whether the arabica rule holds cell by cell on CHIRPS. It was tested on station normals only.
2. Regional harvest shares for Uganda's robusta cycles and Uganda's arabica; a second year for Kenya.
3. The source for humidity and for a water balance.
4. Whether heavy rain (cocoa) and cold (tea) enter the hazard set.
5. Whether 0.8 is the right irrigated share, and how a cut in water allocation on irrigated estates is handled.
6. How the pipeline carries a lagged hazard for oil palm and coconut.
7. A test of each window against a whole-year baseline on project yields, crop by crop.

## References

DOIs were checked on Crossref (DataCite for datasets and theses) on 8 Dec 2026 by the research session; "Read" is what that session read. The research note gives the full list and the papers still closed. The works this record rests on, beyond those in decision 0012:

- Albright AL, Berkoh-Oforiwaa R, Huybers P (2026). Rainfall extremes drive cocoa yield losses across the tropics. *Proceedings of the National Academy of Sciences* 123: e2606123123. <https://doi.org/10.1073/pnas.2606123123> Read: full text (main text; supplementary tables not read).
- Erasmus J, Rhodes R, Van Heerden R (2025). Heat stress in sugarcane. South African Sugarcane Research Institute, web article. <https://sasri.org.za/article/heat-stress-in-sugarcane/> No DOI. Read: full text.
- IFPRI (2024). Global spatially-disaggregated crop production statistics data for 2020, version 2.0 release 2 (SPAM2020 V2r2). Harvard Dataverse. <https://doi.org/10.7910/DVN/SWPENT> Read: dataset metadata and file list. Cell values not checked.
- International Coffee Organization (2019). *Country coffee profile: Uganda.* ICC-124-8. No DOI. Read: full text and Table 2.
- Keating BA, Evenson JP (1979). Effect of soil temperature on sprouting and sprout elongation of stem cuttings of cassava (*Manihot esculenta* Crantz.). *Field Crops Research* 2: 241-251. <https://doi.org/10.1016/0378-4290(79)90026-1> **Not read**; traced through Santanoo et al. (2022).
- Kenya Coffee Platform, KALRO Coffee Research Institute (2020). *Kenya coffee sustainability manual* (review version, 3 Nov 2020). Global Coffee Platform. No DOI. Read: sections 3.2 and 4.4.3.
- Lahive F, Hadley P, Daymond AJ (2019). The physiological responses of cacao to the environment and the implications for climate change resilience. A review. *Agronomy for Sustainable Development* 39: 5. <https://doi.org/10.1007/s13593-018-0552-0> Read: full text.
- Monzon JP, Jabloun M, Cock J, Caliman J-P and others (2022). Influence of weather and endogenous cycles on spatiotemporal yield variation in oil palm. *Agricultural and Forest Meteorology* 314: 108789. <https://doi.org/10.1016/j.agrformet.2021.108789> Read: full text.
- Ngomane DT (2005). MSc thesis on sugarcane growth and temperature, University of KwaZulu-Natal. No DOI. Read: full text, as cited by the research session.
- Rigden AJ, Ongoma V, Huybers P (2020). Kenyan tea is made with heat and water: how will climate change influence its yield? *Environmental Research Letters* 15: 044003. <https://doi.org/10.1088/1748-9326/ab70be> Read: full text.
- Santanoo S, Vongcharoen K, Banterng P, Vorasoot N and others (2022). Physiological and proteomic responses of cassava to short-term extreme cool and hot temperature. *Plants* 11: 2307. <https://doi.org/10.3390/plants11172307> Read: full text.
- Squire GR, Obaga SMO, Othieno CO (1993). Altitude, temperature and shoot production of tea in the Kenyan highlands. *Experimental Agriculture* 29: 107-120. <https://doi.org/10.1017/S0014479700020457> Read: abstract only.
- Uganda Coffee Development Authority (2022-2025). *Monthly reports,* September 2022, June and September 2024, September 2025 (Annex 1). No DOI. Read: full text and annex tables.
- USDA Foreign Agricultural Service (2024). *Kenya: Coffee annual* (GAIN KE2024-0003). No DOI. Read: full text and Graph 1.
- Varma V, Bebber DP (2019). Climate change impacts on banana yields around the world. *Nature Climate Change* 9: 752-757. <https://doi.org/10.1038/s41558-019-0559-9> Read: full text (author manuscript).
