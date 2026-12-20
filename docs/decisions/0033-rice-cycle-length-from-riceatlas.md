# 0033 Rice cycle length from RiceAtlas

**Status:** Accepted, 20 Dec 2026. Pete chose each option on a question card in the CC4A orchestrator session:

- "7 days (Recommended)" for the harvest gap;
- "Build and commit (Recommended)", built in `calendar` version 8;
- "Field time (Recommended)" after the data dictionary was read, built in `calendar` version 9.

Version 9 takes no seedling age off (point 2). That departs from the rice row of [decision 0013](0013-cycle-length-annual-crops.md) ("Cycle length by unit and season, less seedling age"), whose source this record applies. Pete downloaded RiceAtlas himself ("Done, in Downloads") and its data dictionary, both on 20 Dec 2026. Every choice below is **Pending expert review**.

## Context

The `calendar` stage gives rice the median trial cycle of the cell's CC4A warmth band, or the sub-Saharan median where the band has too few trials: 130 to 132 days in the current runs ([decision 0028](0028-cycle-length-zones.md), calendar version 6). No harvest gap is subtracted for rice, because decision 0013 gives none.

RiceAtlas (Laborte et al. 2017) gives rice calendars by sub-national unit for up to three seasons a year. Its African part has 1,304 units in 42 countries; 937 have one season and 367 have two. For each season it gives:

- the start, peak and end of planting and of harvest, as days of the year;
- `MATURITY` in days;
- the seedling age;
- the crop establishment method (`METHOD`).

The data are CC0. The shapefile was downloaded by hand from Harvard Dataverse (doi:10.7910/DVN/JE6R2R) as `RiceCalendar_v1.zip`, 106,939,492 bytes, SHA-256 `607f58db…`. It is kept outside the repository. The data dictionary was not part of that download. Pete downloaded it separately on 20 Dec 2026 as a CSV export of `RiceCalendar_v1_variables.tab` (doi:10.7910/DVN/JE6R2R/D4QJPF, CC0; 2,602 bytes, SHA-256 `c25eb86c…`), and it too is kept outside the repository.

## What the data show

These checks were run on 20 Dec 2026 with the extraction script `scripts/riceatlas_units.py`.

- **`MATURITY` equals harvest peak minus planting peak** (modulo 365) in all 1,671 African seasons that have both dates, including the transplanted ones.
- **The paper and the data dictionary label `MATURITY` as the growing period "from sowing to harvesting"** (Laborte et al. 2017, Table 3; dictionary). But the paper gives planting dates as dates "of sowing or transplanting" (Methods). The dictionary calls them "planting date", and gives `METHOD` as "direct seeded, sowing, planting or transplanting".
  - **For transplanted rice, then, the planting date is the day of transplanting, and `MATURITY` (harvest less planting) is time in the field.** The "from sowing" label is loose.
  - Neither source says so in as many words. The evidence that settles it is below.
- **Subtracting the seedling age gives impossible field cycles.**
  - It leaves less than 90 days in the field in 74 of the 217 transplanted African seasons, and less than 80 in 35: Burkina Faso 32 of 52, Uganda 22 of 27, Niger 12 of 19.
  - Niger's irrigated wet season (planting day 166, harvest day 258, `MATURITY` 92, seedling age 42) would have 50 days in the field. That is too short for rice to flower and fill grain.
  - Read as field time, every transplanted season is plausible: Niger 92 days in the field, 134 from the nursery.
- **No seedling-age step between methods.** Within countries, the median `MATURITY` of transplanted seasons against the others is:
  - shorter in Uganda (−30 days), Cameroon (−15) and Nigeria (−5);
  - the same in Ghana and Egypt;
  - longer in Burkina Faso (+6), Tanzania (+15) and Mali (+18).

  An earlier draft read the equal all-Africa medians (125 against 121 days) as a lean to the "from sowing" label; within countries it is no evidence either way.
- **Seedling age** is 0 for direct-seeded rice and −1 for no data in the paper (Table 3), but the data dictionary says "0 is no data". It is above 0 in 217 African seasons, 0 in 1,399 and −1 in 55.
  - All 217 seasons with a seedling age, and 55 with −1, have `METHOD` "transplanting".
  - Of the 1,399 seasons with 0, 1,135 say "planting", 210 "direct seeding" or "direct-seeded", and 5 "transplanting".
  - So 0 means "direct-seeded or not known", and either reading of 0 leaves nothing to subtract.
- **Units are large in places.** Kenya is a single national unit, while Nigeria, Mali and Niger have many.
- **Matching to the pipeline's seasons** (planting peaks as given). The test was whether a RiceAtlas season has its planting peak near the cell's usual sowing day (`calendar` store, circular distance in days).

  | Run | Season | Cells in a RiceAtlas unit | Planting peak within 45 days of sowing | RiceAtlas `MATURITY` (median) | Current cycle (median) |
  |---|---|---|---|---|---|
  | Sahel | 1 | 117,985 | 84 % (92 % within 60) | 122 | 132 |
  | Kenya | 1 | 31,950 | 18 % (31 % within 60) | 181 | 132 |
  | Kenya | 2 | 19,530 | 12 % (23 % within 60) | 181 | 132 |

  RiceAtlas's Kenya calendar is irrigated-scheme timing: "Rainy season" planting on day 198 (mid-July), 145 days; "Dry season" planting on day 365, 181 days. It does not follow the long and short rains that set the pipeline's sowing dates. Ethiopia's units give 230 days from a day-135 planting.

## Decision

1. **The cycle length is RiceAtlas `MATURITY`** for the matched season (point 3): days from the planting peak to the harvest peak. Start, peak and end are not mixed; the peaks are used.
2. **No seedling age is subtracted** (calendar version 9; Pete, 20 Dec 2026: "Field time"). RiceAtlas planting is the day the crop goes into the field, transplanting for transplanted rice, so `MATURITY` is already time in the field (see "What the data show").
   - The pipeline's sowing day stands for that day, and the planting peak is matched to it unshifted.
   - Version 8 (20 Dec 2026, replaced the same day) subtracted the seedling age where it was above 0, and shifted the matching day by it. That followed 0013's wording and the paper's label, and gave Niger 43-day cycles.
3. **A RiceAtlas season is used only where it matches the cell's season.** Its planting peak must be within 45 days of the cell's usual sowing day, and the nearest such season is taken. Elsewhere the current zone median of decision 0028 stays. This happens where:
   - the cell has no unit;
   - the unit's seasons are irrigated off-season crops;
   - the timing is that of an irrigation scheme, as in Kenya.

   The sowing day stays the pipeline's own ([decision 0024](0024-one-sowing-date-for-annual-crops.md)). RiceAtlas sets only the length.
4. **A cell takes the unit that holds its centre**, as decisions 0005 and 0030 do for MapSPAM.
5. **A rice harvest gap of 7 days is subtracted**, because RiceAtlas gives harvest, not physiological maturity (decision 0013, point 4). Pete chose 7 days on 20 Dec 2026. The plausible range, 0 to 14 days, is the uncertainty of this value (see below). The gap sits in the methods table, so it is also taken off rice's trial medians (decision 0028), which are planting-to-harvest lengths too; before, rice had no gap.
   - Physiological maturity comes about 25 to 38 days after flowering, at about 25 to 28 % grain moisture (Wang et al. 2026; Kwon and Shin 1980).
   - Harvest is best a few days to about 10 days later, at about 20 % moisture (Kwon and Shin 1980). Milling quality falls when harvest is left late (Bunna et al. 2019).
   - Smallholders on a Ghanaian scheme harvested about a week later than recommended (a thesis, not verified).
   - The value is in the `harvest_gap_days` column of the methods table.
   - **Uncertainty: 0 to 14 days.** 0 if harvest is taken as maturity; 14 for late smallholder harvests. Both ends rest on the same sources (Kwon and Shin 1980; Bunna et al. 2019; Wang et al. 2026); none measures the gap in African rice systems.
6. **The stage records the source.** `cycle_source` gets a new value, 11 `riceatlas`. The build details count cells by source.
7. **How it is built.** `scripts/riceatlas_units.py` writes `riceatlas_africa.npz` under the data root: the unit of each 0.05° cell and each unit's calendar. The `calendar` stage reads it through the run setting `rice_calendar` (file name, SHA-256 and `match_days`, 45 by default), as the cane share is read (decision 0030, point 9). RiceAtlas days of the year, counted from 1, become days after 1 January.

## Why

- **A source that tracks the cell's own season.** RiceAtlas is expert-reviewed per unit and season. It also covers the second season and the shorter Sahel varieties, which the trial median of a whole warmth band does not.
- **The matching rule keeps rain-fed and irrigated calendars apart.** The pipeline's seasons are rain seasons. An irrigated dry-season crop, or a scheme planted in July, is a different crop calendar and would give a wrong window if its length were attached to a rain season.
- **45 days** covers the planting window around the peak in 9 African RiceAtlas seasons in 10: the larger of peak to start and peak to end has a median of 20 days and a 90th percentile of 45 days (whole windows: median 31 days, upper quartile 61). A sowing day further from the peak than that is outside the unit's own planting window.

## Consequences

Measured on the rebuilt stores, 20 Dec 2026, calendar version 7 (trial medians only) against version 9. Sowing days and the other crops are unchanged. In version 7, rice had 132 days at the median in both runs; in version 9 it has 125.

- **Sahel run, season 1:** 99,883 of 146,913 cells (68 %) take RiceAtlas lengths. Their cycle moves by −16 days at the median (10th to 90th percentile −37 to −1). The other cells keep the zone median, 7 days shorter.
  - Median by country: Mali 126 days, Nigeria 108, Chad 131, Niger 85, Guinea 110, Burkina Faso 116, Senegal 116.
  - The shortest RiceAtlas cycle is 84 days.
- **Kenya run:** 5,756 of 33,428 first-season cells (17 %) and 2,387 of 19,976 second-season cells (12 %) take RiceAtlas lengths. Most are in units of the neighbouring countries inside the run's box.
  - First season: Tanzania 113 days, Kenya 174, Uganda 113, Ethiopia 223.
  - Second season: Somalia 85 days, Kenya 174.
  - The rest keep the zone median, 7 days shorter. The shortest RiceAtlas cycle is 85 days.
- **Version 8 against version 9:** taking the seedling age off had changed 30 % of Sahel rice cells and 2 % of Kenya's. Niger's median was 43 days in version 8 and is 85 in version 9.
- **Heat and drought windows** shorten or lengthen with the cycle.
- **Stage keys:** each new `calendar` version gets a new key, and the `seasons` stores downstream follow.
- **Licences:** the licence register gains a RiceAtlas row (CC0; credit to Laborte et al. 2017), covering the shapefile and its data dictionary.

## Not decided

1. Whether a coarse unit (Kenya, Ethiopia) should be used even where it matches only partly.
2. Second and third RiceAtlas seasons in cells where the pipeline finds one rain season.
3. Whether `MATURITYS` and `MATURITYE` should give a spread. The paper calls them the onset and end of the maturity duration range but does not say how they were made; they are given in 528 African seasons, none of them transplanted, and hold `MATURITY` in 86 % of those. The dictionary calls them the start and end of "maturity duration". They cannot bound the field cycle of transplanted rice.
4. **Ethiopia's 223-day season in the Kenya run's box.** One Ethiopian unit, planted on day 135, sets the rice cycle of 669 first-season cells, taken as it stands. Whether so long a season should stand there is Pending expert review.

## References

DOIs and author lists checked against Crossref on 20 Dec 2026; what was read is given for each.

- Bunna S, Sereyvuth H, Somaly Y, Ngoy N, Mengsry L, Chea S, Ouk M, Mitchell J, Fukai S (2019; online 2018). Head rice yield of crops harvested by combine and hand at different ripening times in Cambodia. *Experimental Agriculture* 55(1): 132–142. <https://doi.org/10.1017/S0014479717000606>. Abstract only.
- Kotera A, Nawata E, Chuong PV, Giao NN, Sakuratani T (2004). A model for phenological development of Vietnamese rice influenced by transplanting shock. *Plant Production Science* 7(1): 62–69. <https://doi.org/10.1626/pps.7.62>. Abstract only. Transplanting delays heading by 1 to 9 days against direct seeding; not applied here.
- Kwon Y-W, Shin J-C (1980). *Korean Journal of Crop Science* 25(4): 1–9. No DOI. Abstract only.
- RiceAtlas data dictionary, `RiceCalendar_v1_variables.tab` (Harvard Dataverse, doi:10.7910/DVN/JE6R2R/D4QJPF, CC0), CSV export, SHA-256 `c25eb86c329ff9432d2305670cb9cc0ba24c7f230836eb26ad38bbdaa075defb`. Read in full, 20 Dec 2026.
- Laborte AG and others (2017), data: RiceAtlas, Harvard Dataverse, doi:10.7910/DVN/JE6R2R, version 4.1 (7 Feb 2024), CC0 1.0. Record metadata read 20 Dec 2026.
- Laborte AG, Gutierrez MA, Balanza JG, Saito K and others (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4: 170074. <https://doi.org/10.1038/sdata.2017.74>. Full text (Europe PMC, PMC5448352): Table 3 and Methods, "Rice calendar".
- Wang X, Xiao F, Li Z, Liu Z, Baret F, Ding Y, Zhu C, Liu S (2026). Physiology-informed high-throughput phenotyping of grain moisture dynamics provides enhanced insights into rice grain weight formation. *Plant Physiology* 201(3). <https://doi.org/10.1093/plphys/kiag526>. Abstract and part of the full text (HTML).
- Decisions [0005](0005-working-grid.md), [0013](0013-cycle-length-annual-crops.md), [0024](0024-one-sowing-date-for-annual-crops.md), [0028](0028-cycle-length-zones.md), [0030](0030-perennial-windows-and-tiers.md).
