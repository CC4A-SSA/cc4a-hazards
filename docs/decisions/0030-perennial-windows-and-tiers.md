# 0030 Perennial windows, one record per harvest, and percentile drought tiers

**Status:** Proposed, 16 Dec 2026. It builds [decision 0014](0014-perennial-windows-second-pass.md) (perennial windows, accepted as working defaults on 9 Dec 2026) for what CC4A evidence decision 0017 (perennial loss tiers, accepted 16 Dec 2026, cc4a-evidence commit 2134e4e) needs from the pipeline. Pete's rulings on 0017, typed in the CC4A orchestrator session on 16 Dec 2026: "A: one per harvest", "A: loss-defined", "A then C" (arabica, robusta, cocoa and tea get percentile hazard tiers now, crop-model runs later), "Flag beside tier", and "Loss-defined" for sugarcane. The choices below that those rulings and 0014 do not settle are **Pending expert review**.

## Context

Decision 0014 sets each perennial's drought window from the rains (onset and cessation of the `onset` stage), not from a sowing date. Decision 0017 of the evidence tables adds what the tiers need: one tier per harvest; for the four crops without a loss function, tiers by how unusual the season is (percentiles of the window's rain), with the loss "not estimated"; a flag for tree damage beside the extreme tier; and, for sugarcane, the crop-year degree days its own function is defined on. Stream B listed the pipeline's part on 16 Dec 2026: the windows; one record per harvest with an empty slot for a lagged tier; percentile drought tiers for arabica, robusta, cocoa and tea; a `perennial_damage` flag for cocoa and tea ("young tea at risk"); crop-year degree days above 30 °C for cane. Heat percentile tiers for arabica and robusta are **not** ruled and are not built.

## Decision

1. **A stage of its own, `perennials`**, after `calendar`, reading `onset`, `calendar` and `dekads`. It writes `perennials.zarr` with, per crop, harvest (1 or 2), year and cell: the window's first and last day, the window's rainfall, the drought tier, the damage flag, a lagged-tier slot, and for sugarcane the crop-year degree days above 30 °C.
2. **Windows follow each year's own onset and cessation**, as 0014 writes them ("onset S1 + *n* d: from that year's S1 onset"); where a season has no onset in a year, or an onset more than 60 days from the cell's usual onset, or a season shorter than 30 days, the cell's usual dates stand in and the record is marked (`start_flag` 1). The two limits keep out the onset stage's odd years: at Kitale, for example, two years give a season of zero days on day 360 or 348. This differs from the annual crops, whose windows sit on the usual onset every year (decision 0016), because 0014 says so for the perennials. Days are summed in whole dekads by the midpoint rule of the `seasons` stage.
3. **The windows** (0014; S1 and S2 as in the `onset` stage):

    | Crop | Harvest 1 | Harvest 2 |
    |---|---|---|
    | Arabica | Main-season onset + 200 d. Main season: the one whose onset ends the longest dry spell of the climatological year (dry month: under 50 mm or under 40 % of the mean month; no run of dry months: the driest three months), unless the other dry spell is also at least two months long and the rains after it at least 1.3 times larger (three-month totals). Zone override from a shipped table, which 0014 puts above the rule where they disagree: central Kenya and Upper Embu are S1 (on CHIRPS the rule picks the short rains there: January is too wet to count as dry at Nyeri and Kiambu, and Embu's long rains are 1.21 times its short rains, under 1.3); northern Tanzania (Kilimanjaro, Arusha) is S2 (Pete endorsed it on 13 Dec 2026), and where the calendar finds only one season there, the table's fixed day (25 October, the estates' flush) stands in every year, marked as a usual date | The other season's onset + 200 d, only where both flowerings count: where the larger-rains exception chose the main season, in central Kenya and Upper Embu (table), and in the Uganda zones of the table (Mt Elgon, West Nile, western); always only where the calendar finds two seasons |
    | Robusta | Onset S1 + 240 d | Onset S2 + 240 d where the cell has two seasons. West and Central Africa: harvest 1 only, flagged `perennial_default` |
    | Cocoa | Cessation of the year's last season to the next year's onset S1 (one season: cessation to the next onset) | — |
    | Tea | Two seasons: cessation S2 to the next onset S1 + 30 d. One season: from the dekad the climatological mean temperature rises back above 13 °C to onset S1 + 30 d; where it never falls to 13 °C, from cessation | — |
    | Banana, plantain | Crop year from onset S1: onset S1 to onset S1 + 365 d | — |
    | Sugarcane, rain-fed | One season: onset S1 to cessation S1. Two seasons: onset S1 + 365 d | — |

    No heat window, index or tier is built for arabica or robusta (not ruled); the 1600 m split of 0014 waits with them. Robusta in West and Central Africa (cells west of 28° E) keeps harvest 1 only, flagged `perennial_default`, as 0014 says.
4. **Cell zones of the shipped table are boxes** (`src/cc4a_hazards/data/perennial_zones.csv`: zone, crop, rule (`main_s1`, `main_s2`, `both`), south, north, west, east, a fallback day, source). Boxes are coarse; the table names its sources (the research note's zone calendars) and is the place to refine them.
5. **One record per harvest.** Harvest 1 and 2 are an axis; a crop with one harvest leaves harvest 2 empty. A `tier_lagged` slot for harvest *t* + 1 is written with the carry-over share λ = 0 (0017, ruling 1), so it is all "no lagged tier" until evidence gives λ.
6. **Percentile drought tiers** for arabica, robusta, cocoa and tea: the window's rainfall of each year is compared with the cell's own distribution over all its years with a value (1982 to 2024 in the current runs, the season years of the `onset` stage): moderate at or below the 10th percentile, severe at or below the 5th, extreme at or below the 2nd (`numpy.percentile`, linear). 0 is no tier, 255 no value. The store says the loss is "not estimated" for these crops; it is not 0. Tea's index will become a water balance (0014, not decided 3); rain stands in.
7. **`perennial_damage`**, beside the tier: 1 where a cocoa or tea record is in the extreme drought tier, with the meanings "trees at risk" (cocoa) and "young tea at risk" (tea; no age layer exists).
8. **Sugarcane degree days**: sine degree days above 30 °C (decision 0015, corrected temperatures) over the crop year, onset S1 + 365 d, for every cell with a first season; stream B applies the loss-defined edges (1,054, 2,877, 6,931) and the cane area. The irrigated share of 0014 is applied (point 9).
9. **Irrigated share of sugarcane** (added 16 Dec 2026, after the MapSPAM download Pete approved: "Yes, H may"). As 0014 sets it: irrigated physical area over all physical area in MapSPAM 2020 (the Adaptation Atlas's sub-Saharan version, band `sugc`), and no cane drought where the share is 0.8 or more: the cane window, its rainfall and its start flag are written as no value there. The share is written per cell (`cane_irrigated_share`), so stream B can score drought on the rain-fed share below 0.8 and heat on the irrigated share, as 0014 says ("Heat applies to irrigated cane only"); the crop-year degree days stay in every cell for that. Built by `scripts/cane_irrigated_share.py` into `cane_irrigated_share.npz` under the data root, pinned by SHA-256 in the run setting `cane_irrigation`. Two choices of this record, **Proposed, Pending expert review**:
    - **Each 0.05° cell takes the share of the MapSPAM cell (5 arc-minutes) that holds its centre**, with no averaging; a MapSPAM cell covers about 2.8 run cells, which all get its share. When cane results are moved back to the MapSPAM grid, the exposure stage applies the cut again on each MapSPAM cell's own share ([decision 0032](0032-results-to-mapspam-grid-and-gaul-units.md), point 5).
    - **A cell where MapSPAM has no cane has no share** (255 in the store) and keeps its cane drought window, as if rain-fed: it carries no cane area, so it adds nothing once stream B weights by area.
10. **Cane heat against its range of validity** (added 18 Dec 2026, after Pete's "Same rule (Recommended)" on 17 Dec 2026 gave cane one moderate heat tier, 1,054 to 2,200 crop-year degree days; CC4A evidence decision 0017, amendment of 17 Dec 2026). The stage writes `cane_heat_beyond_valid_range` per year and cell: the crop-year degree days against the range of the cane heat loss function, read from the evidence snapshot shipped with the package (valid to 2,200), coded as the `seasons` stage codes heat (decision 0022). The stage now reads the snapshot, so its key carries the snapshot's checksum (stage field `evidence`, decision 0008), and its version is 2. The tier itself is not set here: stream B applies the `hazard_loss` band, as for every crop. Crop-years above 2,200 keep their degree days and are flagged `above_maximum`, and are treated as every other crop's seasons beyond the range are under decision 0022: they keep their estimate, at low confidence (Pete, 18 Dec 2026, typed in the CC4A orchestrator session: "Same as other crops (Recommended)"; stream B changes its rows from "not tiered" to match). Committed and rebuilt on Pete's "Commit and rebuild (Recommended)", 18 Dec 2026. The loss-function snapshot is re-pinned to cc4a-evidence commit b974ccd, which holds B's cane tier rows (22a8f60); its ranges are unchanged, so no stage key changes for it.

## Why

- **0014 and 0017 decide the method**; this record only maps it onto the pipeline's stages and data.
- **A stage of its own** keeps the annual `seasons` stage unchanged: perennials need year-specific windows, two harvests, and tiers that the annual crops get later in `probability`.
- **Percentiles against the cell's own record** are what ruling 3 asks for, and need no loss function.

## Consequences

- **The tiers of the four tree crops mean "how rare", not "how much loss"**, until the crop-model runs give functions.
- **No heat tiers** for the tree crops; sugarcane's crop-year degree days are written for stream B.
- **The arabica rule is applied cell by cell on CHIRPS**, which 0014 lists as untested (not decided 1). The stage report counts how often each branch of the rule fires.
- **Cane drought is gone where MapSPAM puts 80 % or more of the cane under irrigation**: 80 % of the Sahel box's cane area (Senegal valley estates) and 5 % of Kenya's (16 Dec 2026 builds). MapSPAM places irrigated area from national shares and irrigation maps of about 2005, so newer schemes may be missed (research note, *Irrigation layer*).
- **Against the 0017 heat edges** (1,054 / 2,877 / 6,931 crop-year degree days above 30 °C), Sahel cane reaches moderate in 0.19 % of crop-years weighted by all cane area (stream B's figure) and 0.24 % weighted by irrigated area; none reaches severe; Kenya none.

## Not decided

1. Whether 0.8 is the right cut-off, and how reservoir drought on irrigated estates is handled (0014, not decided 5).
2. Tea's water balance.
3. Heat percentile tiers for arabica and robusta (put to Pete by the orchestrator; stream B recommends waiting for the model runs).
4. Whether the percentile years should be fixed (1991 to 2020) rather than all years with a value.
5. Oil palm, coconut, rubber, cashew, mango, citrus: not built (0014 gives crop years flagged `perennial_default` or `perennial_lagged`; no tiers are asked for).

## References

- Decisions 0011, 0014, 0015, 0016 and the research note [Hazard windows for perennial and multi-year crops](../research/perennial-windows.md), which holds the evidence and its references.
- CC4A evidence tables, decision 0017 (perennial loss tiers), cc4a-evidence commit 2134e4e6d61d72b2cd9fd5890a2adc16344fd62b.
