# 0011 When seasons start: rainfall onset, checked against ASAP

**Status:** Proposed, 4 Dec 2026. Pete asked for two sources of season start, compared: rainfall onset from the pipeline's own daily rainfall (A) and JRC ASAP crop phenology (B). A is built as the `onset` stage so it can be tested; built does not mean accepted. Cycle lengths for crops outside the Concern table are proposed below, not decided. The cut-off of the harmonic ratio stays at 1.0 (Pete, 13 Dec 2026: "Keep 1.0"), with 0.8 as the sensitivity run.

## Context

Decision 0004 sets a season window as the season start plus the crop's cycle length, with up to two seasons a year and a weight for each. The 19 Nov 2026 design note proposed ASAP phenology for the start and the number of seasons. Its known weaknesses: ASAP measures greenness, not planting, so it cannot see a second crop under a canopy that never dries (Kenya's western highlands); it is one average calendar for 2003 to 2016; and its licence had not been checked.

The heat check ([Kenya heat check](../explanation/kenya-heat-check.md)) showed that the sowing date matters: a window placed a month off falls in different weather.

## Decision

**A. Season start from each year's rainfall** (stage `onset`), after Dunning, Black and Allan (2016), an objective method made for the whole of Africa and tested on CHIRPS among other datasets:

1. A cell's regime comes from the ratio of the second to the first harmonic of its mean annual cycle of daily rainfall: above 1, two rainy seasons a year; otherwise one. A cell whose daily rainfall varies by less than 1 mm a day is dry.
2. The climatological season is found from the cumulative sum of mean daily rainfall less its annual mean: start at its minimum, end at the following maximum. For two seasons the sum is smoothed (30-day running mean) and the two longest minimum-maximum pairs are kept; the one starting between 31 May and 27 October is the second season.
3. In each year, the same cumulative anomaly of that year's rainfall, searched from 50 days before the climatological start to 50 after its end (20 for two seasons): onset is the day after its minimum, cessation the day of the largest value after it.

The paper leaves some choices open; they are made in the module (`cc4a_hazards.onset`) and listed there: a 365-day annual cycle without 29 February; circular treatment of the year, so that a season can cross 1 January; harmonics of the mean annual cycle; dates counted from 1 January of the year in which the season starts; no onset where the search window reaches outside the record or holds a gap; a flag where the minimum or maximum lies on the window's edge; and a separate flag where the rains never came.

**A season that did not begin is recorded as such.** Where the cumulative anomaly falls to the last day of the search window, no season began that year. This is not missing data: it is the failure of the rains, and it is kept, with a flag, for the drought hazard.

**B. ASAP phenology as a check,** not as the source. Version 5 of the phenology and version 4 of the crop mask (JRC; reuse authorised with acknowledgement under the European Commission's reuse policy) are kept outside the repository; `scripts/compare_season_starts.py` gathers them to the run's cells and compares.

### Kenya, 1982 to 2024

- 33,428 land cells with rainfall: 13,452 with one rainy season, 19,976 with two, none dry. Kenya run, 35 seconds.
- An onset is found in 93 % of season-years of the first season and 79 % of the second. Every other season-year is one in which the rains did not begin; none is missing data. The years with most such cells are the known failures: for the long rains 2000 (35 % of cells), 1999, 1984 and 2011; for the short rains 2005 (84 % of two-season cells), 1998, 2010, 1985 and 1983.

**Against ASAP,** over 6,764 cells where crops are grown (ASAP cropland at least 10 % and crop area in MapSPAM 2020), each counted by the physical area of all crops:

| | ASAP: one season | ASAP: two |
|---|---|---|
| Rainfall: one season | 42.1 % | 10.0 % |
| Rainfall: two | 4.7 % | 43.2 % |

The two agree on the number of seasons over 85 % of the crop area. Start of season, rainfall onset (median over the years) less ASAP's start, days:

| Cells | Share of crop area | Median | Middle half | Within 30 days |
|---|---|---|---|---|
| One season in both | 42 % | −12 | −19 to −5 | 93 % |
| Two in both: first season | 43 % | −14 | −19 to −8 | 94 % |
| Two in both: second season | 43 % | −4 | −15 to +5 | 84 % |
| Two by rainfall, one by ASAP | 5 % | −16 | −22 to −10 | 89 % |

- **The rains start one to two dekads before the crop greens up**, as expected, and the two sources place the seasons in the same weeks over most of the crop area.
- **Where they disagree on the number of seasons**, it is mostly in the south-east (Kibwezi, the edges of Machakos and Makueni) and south Nyanza: places with two rainy seasons of very unequal size, where the harmonic ratio falls just under 1 (0.93 in a cell near Kibwezi with 196 mm in November and 113 mm in April) and the method finds one long season from October to May. ASAP sees two there.
- **The cut-off of the harmonic ratio** was tried at other values: agreement with ASAP is 85.5 % at 1.0, 87.6 % at 0.8, 85.6 % at 0.6. The paper's value is kept; 0.8 is the sensitivity to run. ASAP is no ground truth here: it misses the second season of the western highlands.

Rerun:

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards onset runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run --with rasterio --with matplotlib python \
    scripts/compare_season_starts.py runs/kenya.yaml ASAP_DIR SPAM_PHYS_AREA.csv \
    data/reports/season_starts_kenya
```

`ASAP_DIR` holds `phenonseasons_v05.tif`, `phenos1_v05.tif`, `phenos2_v05.tif` and `asap_mask_crop_v04.tif` from <https://agricultural-production-hotspots.ec.europa.eu/files/>. `SPAM_PHYS_AREA.csv` is `spam2020V1r2_SSA_A_TA.csv` of MapSPAM 2020 (Atlas release).

## Cycle length: proposed order of sources

**Replaced on 9 Dec 2026 by [decision 0013](0013-cycle-length-annual-crops.md),** which sets the method by crop group. The order below is kept as the record of what was proposed.

A window is the start plus the crop's cycle length (decision 0004). Pete's choice is the Concern Worldwide (2017) stage durations, already in the package and behind the heat windows of decision 0007. They cover 16 crops, and give no durations for cassava, pigeon pea, sweet potato or indica rice. The CC4A evidence work lists 48 crops (MapSPAM naming), 18 of them with heat or drought thresholds. Proposed, for a crop without Concern durations, in order:

1. **Concern Worldwide (2017)** stage durations, summed;
2. **trial-based planting-to-harvest norms for sub-Saharan Africa** from ERA 2026.1, derived by the CC4A evidence work (Stream A3): the median of trials with well-dated planting and harvest. Internal until Pete has seen them (17 Dec 2026: since 16 Dec 2026 they may be published with attribution, Pete: "Public, attribute"; ERA values: Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](../data/licences.md));
3. **GGCMI phase 3 crop calendars** (Jägermeyr et al. 2021), planting to maturity at 0.5°, which vary by place. Not downloaded;
4. **a default** of 120 days, flagged.

EcoCrop cycle lengths are not used: the evidence work found them too long for Africa (maize 65 to 365 days).

Where Concern and the ERA norms overlap they mostly agree in the middle (maize 115 to 165 days in Concern, median 134 in ERA trials; common bean 95 to 120 and 101), but not for yam (105 to 125 against 222, from five trials) or cowpea (80 to 100 against 73). These totals are rough sums of stage durations, some of which are shared between stages. ERA values: Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](../data/licences.md).

## Consequences

- **The calendar can move with each year's rains.** A season window can start at that year's onset, not at an average date. Whether it should, or whether the mean onset is used with the year's onset only for drought, is for the calendar stage.
- **A failed season is visible** in the data, by year and cell, before any threshold is applied.
- **The second-season weights** (decision 0004, points 5 to 9) are still to be built, from the table of second-season shares in national statistics and MapSPAM.
- **Not checked yet:** dry margins (none of Kenya's cells counted as dry by the method's rule), the Sahel and southern Africa, and places with three seasons.

## Not decided

1. The cut-off of the harmonic ratio (1.0, or 0.8). Settled 13 Dec 2026: Pete chose "Keep 1.0", the paper's value; 0.8 is run as the sensitivity check.
2. Whether a season window starts at each year's onset or at the mean onset. Settled by [decision 0016](0016-window-position.md), 9 Dec 2026: the usual onset.
3. Cycle lengths for crops outside Concern: the order above. Settled as a working default by [decision 0013](0013-cycle-length-annual-crops.md), 9 Dec 2026.
4. How a season that did not begin enters the drought hazard: as a failed season (the worst tier), or as no season. Settled for now by [decision 0019](0019-late-and-failed-starts.md), 10 Dec 2026: a flag beside the tier, no change to the loss.

## References

Each DOI was checked on Crossref on 4 Dec 2026.

- Dunning CM, Black ECL, Allan RP (2016). The onset and cessation of seasonal rainfall over Africa. *Journal of Geophysical Research: Atmospheres* 121: 11405-11424. <https://doi.org/10.1002/2016JD025428> **Read in full** (open copy in the University of Reading repository), in a literature search made for this record. Supporting information not read.
- Rembold F, Meroni M, Urbano F, Csak G, Kerdiles H, Perez-Hoyos A, Lemoine G, Leo O (2019). ASAP: A new global early warning system to detect anomaly hot spots of agricultural production for food security analysis. *Agricultural Systems* 168: 247-257. <https://doi.org/10.1016/j.agsy.2018.07.002> **Not read**; cited for the dataset.
- European Commission, Joint Research Centre; Meroni M, Rembold F and others (2025). *The warning classification scheme of ASAP*, v8.0. Publications Office of the European Union. <https://data.europa.eu/doi/10.2760/6814458>, JRC140585. **Not read**; the citation the ASAP download page asks for. The page's description of the phenology files and the licence were read.
- Jägermeyr J, Müller C, Ruane AC, Elliott J, Balkovic J, Castillo O and others (2021). Climate impacts on global agriculture emerge earlier in new generation of climate and crop models. *Nature Food* 2: 873-885. <https://doi.org/10.1038/s43016-021-00400-y> **Not read**; the source usually cited for the GGCMI phase 3 crop calendars.
- Concern Worldwide (2017): see [decision 0006](0006-heat-tiers.md).
