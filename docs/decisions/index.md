# Decisions

One short record per design decision: the context, the decision and what follows from it. Together the records are the log of how the method was developed. A record that sets a scientific method cites the literature it rests on. A record is not edited once accepted. A later record supersedes it.

| # | Decision | Status |
|---|---|---|
| [0001](0001-python-package-and-tooling.md) | Python package and tooling | Proposed |
| [0002](0002-dekadal-cube.md) | Dekadal cube that sums | Proposed |
| [0003](0003-named-dimensions.md) | Named dimensions | Proposed |
| [0004](0004-season-assignment.md) | Season assignment | Partly accepted |
| [0005](0005-working-grid.md) | Working grid | Proposed |
| [0006](0006-heat-tiers.md) | Heat tiers from crop temperature bands | Bands accepted, numbers open. Per-stage rule superseded by 0007 |
| [0007](0007-heat-windows.md) | Heat windows: where in the season heat is judged | Windows, stages and lowest-value rule accepted. Day rule per tier proposed. Numbers open |
| [0008](0008-stage-outputs.md) | Stage outputs: keys, safe completion and provenance | Proposed, built |
| [0009](0009-daily-copy-and-dekadal-cube.md) | The daily copy and what the dekadal cube holds | Proposed, built. Fills in 0002 |
| [0010](0010-correcting-the-temperature-level.md) | Correcting the level of the temperature source | Correction chosen. Method proposed, built as `tmax-offset` |
| [0011](0011-season-starts.md) | When seasons start: rainfall onset, checked against ASAP | Proposed, built as `onset` |
| [0012](0012-perennial-windows.md) | Hazard windows for perennial and multi-year crops | Superseded by 0014 |
| [0013](0013-cycle-length-annual-crops.md) | Cycle length for annual crops: method by crop group | Accepted as a working default; all values pending expert review. Not built. Replaces the order proposed in 0011 |
| [0014](0014-perennial-windows-second-pass.md) | Hazard windows for perennial and multi-year crops, second pass | Accepted as working defaults; all values pending expert review. Not built. Supersedes 0012 |
| [0015](0015-degree-days.md) | Degree days from daily minimum and maximum temperature | Basis for maize and the correction of minimum temperature accepted. Rest proposed, built as `acquire-tmin` and in `dekads` |
| [0016](0016-window-position.md) | Where a season window sits: the usual onset, not each year's | Accepted. The statistic for the usual onset is proposed. Built in `calendar` |
| [0017](0017-first-calendar.md) | The first season calendar: what it holds and the parameters it uses | Proposed, built as `calendar`. All parameters pending expert review |
| [0018](0018-maturity-classes.md) | Maturity classes fitted to the rainy season | Accepted, built in `calendar`: four maize classes, 45 days after the rains. Values pending expert review |
| [0019](0019-late-and-failed-starts.md) | Late and failed season starts are flags; the onset method is tested before the usual onset is fixed | Flags and the test accepted. Definitions proposed. Test run, choice open. Flags not built |
| [0020](0020-sowing-delay.md) | Sowing is 15 days after the usual onset in one-season West Africa, and on it elsewhere | Accepted, built in `calendar`. The value is pending expert review |
| [0021](0021-sahel-cap-45-days.md) | The Sahel's fixed sorghum and millet lengths are cut at 45 days after the rains | Accepted, built in `calendar`. Supersedes the 15-day cap of 0013. Pending expert review |
| [0022](0022-range-of-validity-flag.md) | Seasons outside a loss function's range of validity are flagged and kept at low confidence | Accepted, built as `validity` and called from `probability`. The stage is not built. Ranges pending expert review in the evidence tables |
| [0023](0023-maize-classes-base-8.md) | Maize classes are counted above 8 °C; the step at 1,100 mm is kept and marked | Accepted, built in `calendar` (version 5). Supersedes the base and values of 0018, point 5. Pending expert review |
| [0024](0024-one-sowing-date-for-annual-crops.md) | One sowing date for all annual crops, cassava included; perennials keep their own windows | Accepted. Supersedes the anchor of cassava's window in 0014. Not built (perennial windows) |
| [0025](0025-minimum-near-water-flag.md) | Cells where the minimum temperature is suspect near water are flagged, and their values kept | Accepted, built in `seasons`. Limits pending expert review |
| [0026](0026-seasons-stage.md) | The `seasons` stage: each crop's hazard metrics by season and year, with their flags | Accepted, built as `seasons`. Carries the flags of 0019, 0022 and 0025 |
| [0027](0027-minimum-temperature-offset.md) | The minimum temperature gets its own offset, fitted on CLIMAT stations | Accepted, built as `tmin-offset`. Supersedes point 5 of 0015. Fit pending expert review |
| [0028](0028-cycle-length-zones.md) | Trial medians of cycle length by zone (CC4A warmth bands; Köppen–Geiger before), not by country | Accepted in part (cowpea, groundnut, soybean, rice), built in `calendar` v7. Zone layer for the Hub with its own session |
| [0029](0029-cc4a-climate-zones.md) | CC4A climate zones for Africa south of the Sahara: named zones (warmth, dryness, rainy seasons), the Atlas zones rebuilt, FAO eight classes | Proposed; Pete's choices of 16 Dec 2026 (warmth bands for cycle lengths, named zones lead the Hub record). Built as `zones`. Class limits pending expert review |
| [0030](0030-perennial-windows-and-tiers.md) | Perennial drought windows, one record per harvest, percentile drought tiers and the damage flag (for CC4A evidence decision 0017) | Proposed, built as `perennials` |
| [0031](0031-heat-window-capped-at-cycle.md) | Heat windows in days from sowing, cut at the end of the cycle: maize and the general cereal row, sowing to min(150 days, cycle) | Accepted in part (Pete, 16 Dec 2026: "Cap at cycle", "Extend to cereals"); built in `seasons` v4, stores rebuilt once the evidence table carries the columns |
| [0032](0032-results-to-mapspam-grid-and-gaul-units.md) | Hazard results moved to the MapSPAM 5 arc-minute grid by area-weighted mean (results only, coast cells kept and flagged), totalled by GAUL 2024 unit split by coverage; cane irrigation cut reapplied at 5 arc-minutes | Draft (Pete, 18–19 Dec 2026: "Area-weighted mean", "Split by coverage", "Keep and flag"); not built |
| [0033](0033-rice-cycle-length-from-riceatlas.md) | Rice cycle length from RiceAtlas: the unit's season planted within 45 days of the cell's sowing, `MATURITY` (time in the field, no seedling-age deduction) less a 7-day harvest gap; trial medians elsewhere, also less 7 days | Accepted, Pending expert review (Pete, 20 Dec 2026: "7 days", "Build and commit", "Field time"); built in `calendar` v9 |

Status is one of *Proposed*, *Accepted*, *Superseded*. *Built* means the code follows the record so that it can be tested; it does not mean the record is accepted.
