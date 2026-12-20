# 0033 Rice cycle length from RiceAtlas

**Status:** Accepted, 20 Dec 2026 (Pete, on question cards in the CC4A orchestrator session: "7 days (Recommended)" for the harvest gap, and "Build and commit (Recommended)"). Built in `calendar` version 8. **Open point, Pending expert review: the seedling-age deduction (point 2).** It gives impossible field cycles in places (Niger irrigated: 92 − 42 − 7 = 43 days), so the version 8 rice cycles of transplanted units are not settled; Pete, 20 Dec 2026: "Wait for variables.tab" (Not decided, item 4). It applies the rice row of [decision 0013](0013-cycle-length-annual-crops.md) ("Cycle length by unit and season, less seedling age", from RiceAtlas), now that Pete has downloaded RiceAtlas himself (20 Dec 2026, typed in the CC4A orchestrator session: "Done, in Downloads"). Every choice below is **Pending expert review**.

## Context

The `calendar` stage gives rice the median trial cycle of the cell's CC4A warmth band, or the sub-Saharan median where the band has too few trials: 130 to 132 days in the current runs ([decision 0028](0028-cycle-length-zones.md), calendar version 6). No harvest gap is subtracted for rice, because decision 0013 gives none.

RiceAtlas (Laborte et al. 2017) gives rice calendars by sub-national unit for up to three seasons a year. Its African part has 1,304 units in 42 countries; 937 have one season and 367 have two. For each season it gives:

- the start, peak and end of planting and of harvest, as days of the year;
- `MATURITY` in days;
- the seedling age;
- the crop establishment method (`METHOD`).

The data are CC0. The shapefile was downloaded by hand from Harvard Dataverse (doi:10.7910/DVN/JE6R2R) as `RiceCalendar_v1.zip`, 106,939,492 bytes, SHA-256 `607f58db…`. It is kept outside the repository. The data dictionary (`variables.tab`) was not part of the download.

## What the data show

These checks were run on 20 Dec 2026 with the extraction script `scripts/riceatlas_units.py`.

- **`MATURITY` equals harvest peak minus planting peak** (modulo 365) in all 1,671 African seasons that have both dates, including the transplanted ones.
- **The paper defines `MATURITY` as the growing period "from sowing to harvesting"** (Laborte et al. 2017, Table 3), and its planting dates as dates "of sowing or transplanting" (Methods). Together with the identity above, this means the planting dates of transplanted units are nursery sowing dates, or the definition is loose and `MATURITY` is time in the field. The paper does not say which.
- **The data lean to the paper's reading.** If `MATURITY` were time in the field, transplanted seasons should be about one seedling age (median 28 days) shorter than direct-seeded ones of similar varieties. They are not: the medians are 125 days for the 217 seasons with a seedling age and 121 days for the 1,399 with seedling age 0. Countries differ (from −18 to +30 days), so this is a lean, not a proof.
- **Seedling age** is 0 for direct-seeded rice and −1 for no data (Table 3). It is above 0 in 217 African seasons, 0 in 1,399 and −1 in 55.
- **Units are large in places.** Kenya is a single national unit, while Nigeria, Mali and Niger have many.
- **Matching to the pipeline's seasons** (planting peaks as given, before the seedling-age shift of point 2). The test was whether a RiceAtlas season has its planting peak near the cell's usual sowing day (`calendar` store, circular distance in days).

  | Run | Season | Cells in a RiceAtlas unit | Planting peak within 45 days of sowing | RiceAtlas `MATURITY` (median) | Current cycle (median) |
  |---|---|---|---|---|---|
  | Sahel | 1 | 117,985 | 84 % (92 % within 60) | 122 | 132 |
  | Kenya | 1 | 31,950 | 18 % (31 % within 60) | 181 | 132 |
  | Kenya | 2 | 19,530 | 12 % (23 % within 60) | 181 | 132 |

  RiceAtlas's Kenya calendar is irrigated-scheme timing: "Rainy season" planting on day 198 (mid-July), 145 days; "Dry season" planting on day 365, 181 days. It does not follow the long and short rains that set the pipeline's sowing dates. Ethiopia's units give 230 days from a day-135 planting.

## Decision (proposed)

1. **The cycle length is RiceAtlas `MATURITY`** for the matched season (point 3): days from the planting peak to the harvest peak. Start, peak and end are not mixed; the peaks are used.
2. **The seedling age is subtracted where it is above 0**, as decision 0013 says, following the paper's definition: `MATURITY` runs from sowing, and the field period of transplanted rice is `MATURITY − SEED_AGE`. Where the seedling age is 0 or −1, nothing is subtracted, and −1 is counted in the report. The pipeline's sowing day stands for the day the crop goes into the field. For the matching of point 3, the field day of a transplanted season is its planting peak plus the seedling age. This touches 217 of 1,671 African seasons.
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
6. **The stage records the source.** `cycle_source` gets a new value, 11 `riceatlas`. The build details count cells by source, and the first-season cells whose matched season has no seedling age.
7. **How it is built.** `scripts/riceatlas_units.py` writes `riceatlas_africa.npz` under the data root: the unit of each 0.05° cell and each unit's calendar. The `calendar` stage reads it through the run setting `rice_calendar` (file name, SHA-256 and `match_days`, 45 by default), as the cane share is read (decision 0030, point 9). RiceAtlas days of the year, counted from 1, become days after 1 January.

## Why

- **A source that tracks the cell's own season.** RiceAtlas is expert-reviewed per unit and season. It also covers the second season and the shorter Sahel varieties, which the trial median of a whole warmth band does not.
- **The matching rule keeps rain-fed and irrigated calendars apart.** The pipeline's seasons are rain seasons. An irrigated dry-season crop, or a scheme planted in July, is a different crop calendar and would give a wrong window if its length were attached to a rain season.
- **45 days** covers the planting window around the peak in 9 African RiceAtlas seasons in 10: the larger of peak to start and peak to end has a median of 20 days and a 90th percentile of 45 days (whole windows: median 31 days, upper quartile 61). A sowing day further from the peak than that is outside the unit's own planting window.

## Consequences

Measured on the rebuilt stores, 20 Dec 2026 (calendar version 7 against 8; other crops and sowing days unchanged). In the version 7 stores, rice had 132 days at the median.

- **Sahel, season 1:** 85,459 of 146,913 cells (58 %) take RiceAtlas lengths; their median moves by −24 days (10th to 90th percentile −45 to −1). Every other cell keeps the zone median, 7 days shorter. The run's median goes from 132 to 125 days.
  - By country: Mali 96 days at the median, Nigeria 108, Chad 131, Niger 43, Guinea 110, Senegal 116.
  - 280 of the matched cells have no seedling age.
- **Kenya run:** 5,695 of 33,428 first-season cells (17 %) and 2,562 of 19,976 second-season cells (13 %) take RiceAtlas lengths. Most come from units in the neighbouring countries inside the run's box:
  - first season: Tanzania 113 days, Kenya 174, Uganda 85, Ethiopia 223;
  - second season: Somalia 85 days, Kenya 113.

  The rest keep the zone median, 7 days shorter. The run's median goes from 132 to 125 days.
- **Heat and drought windows** shorten or lengthen with the cycle.
- **Stage keys:** a new `calendar` version gets a new key, and the `seasons` stores downstream follow.
- **Licences:** the licence register gains a RiceAtlas row (CC0; credit to Laborte et al. 2017).

## Not decided

1. Whether a coarse unit (Kenya, Ethiopia) should be used even where it matches only partly.
2. Second and third RiceAtlas seasons in cells where the pipeline finds one rain season.
3. Whether `MATURITYS` and `MATURITYE` should give a spread. The paper calls them the onset and end of the maturity duration range but does not say how they were made; they bracket `MATURITY` in only 27 % of African seasons.
4. **Whether `MATURITY` is time from nursery sowing (the paper's definition, taken here) or time in the field (point 2).** The data dictionary (`variables.tab`) or the authors could settle it.
   - The built stores show that, for some units, the field-time reading must be right. Subtracting the seedling age leaves less than 90 days in the field in 74 of the 217 transplanted African seasons, and less than 80 in 35.
   - The clearest case is Niger's irrigated wet season: planting day 166, harvest day 258, `MATURITY` 92, seedling age 42. Subtracting gives 50 days in the field, and 43 days less the harvest gap. That is too short for rice to flower and fill grain.
   - In the Sahel run, 6,142 RiceAtlas cells (7 %) have a cycle under 70 days, nearly all in Niger. In the Kenya run, 351 have a cycle under 83 days.
   - Not subtracting the seedling age where the remainder would be implausibly short, or not subtracting it at all, are the options. This goes to Pete.

## References

DOIs and author lists checked against Crossref on 20 Dec 2026; what was read is given for each.

- Bunna S, Sereyvuth H, Somaly Y, Ngoy N, Mengsry L, Chea S, Ouk M, Mitchell J, Fukai S (2019; online 2018). Head rice yield of crops harvested by combine and hand at different ripening times in Cambodia. *Experimental Agriculture* 55(1): 132–142. <https://doi.org/10.1017/S0014479717000606>. Abstract only.
- Kotera A, Nawata E, Chuong PV, Giao NN, Sakuratani T (2004). A model for phenological development of Vietnamese rice influenced by transplanting shock. *Plant Production Science* 7(1): 62–69. <https://doi.org/10.1626/pps.7.62>. Abstract only. Transplanting delays heading by 1 to 9 days against direct seeding; not applied here.
- Kwon Y-W, Shin J-C (1980). *Korean Journal of Crop Science* 25(4): 1–9. No DOI. Abstract only.
- Laborte AG and others (2017), data: RiceAtlas, Harvard Dataverse, doi:10.7910/DVN/JE6R2R, version 4.1 (7 Feb 2024), CC0 1.0. Record metadata read 20 Dec 2026.
- Laborte AG, Gutierrez MA, Balanza JG, Saito K and others (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4: 170074. <https://doi.org/10.1038/sdata.2017.74>. Full text (Europe PMC, PMC5448352): Table 3 and Methods, "Rice calendar".
- Wang X, Xiao F, Li Z, Liu Z, Baret F, Ding Y, Zhu C, Liu S (2026). Physiology-informed high-throughput phenotyping of grain moisture dynamics provides enhanced insights into rice grain weight formation. *Plant Physiology* 201(3). <https://doi.org/10.1093/plphys/kiag526>. Abstract and part of the full text (HTML).
- Decisions [0005](0005-working-grid.md), [0013](0013-cycle-length-annual-crops.md), [0024](0024-one-sowing-date-for-annual-crops.md), [0028](0028-cycle-length-zones.md), [0030](0030-perennial-windows-and-tiers.md).
