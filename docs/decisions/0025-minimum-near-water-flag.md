# 0025 Cells where the minimum temperature is suspect near water are flagged, and their values kept

**Status:** Accepted, 13 Dec 2026. Pete's words, typed in the CC4A orchestrator session: "Flag, keep values". Built in `seasons` ([decision 0026](0026-seasons-stage.md)). An interim rule until the minimum is checked against stations or a fix is published. The two limits below are **Pending expert review**.

## Context

CHIRTS-ERA5 makes the daily minimum as the daily maximum less ERA5's daily range. ERA5's cells are about 31 km wide (Hersbach et al. 2020); on a coast or a lake shore part of each is water, whose daily range is small, so the source's range shrinks and its minimum is too warm ([daily sources, known flaws](../data/daily-sources.md#known-flaws)). In the Kenya box the median range is 3.6 °C in cells next to the sea, 5.7 °C three to four cells in, 8.9 °C nine to twenty cells in. At Mtwapa it is 4.7 °C. 3.4 % of Kenyan cells and 0.5 % of Sahel cells have a mean range under 6 °C. Degree days, which use the minimum, are too high there: at Mtwapa a minimum 4 °C lower would give 142 degree days above 30 °C a year in place of 195. No published correction exists, and no station minimum has been compared yet.

The two sources hold values over Lake Victoria and Lake Turkana, so lakes do not show as missing cells.

## Decision

1. **Each cell gets a flag `tmin_near_water`,** with two bits:
    - **1, near the sea:** within 4 cells (0.2° at the runs' 0.05°) of a cell of the box that has no temperature. That is how the sea shows in the source.
    - **2, narrow range:** the mean daily range over the whole run (mean maximum less mean minimum, from the dekadal cube) is under 6 °C. This catches lake shores and coasts alike, and any other cell where the minimum is implausibly close to the maximum.
2. **Values are kept.** Degree days and every other measure are computed as elsewhere. A flagged cell's results are shown at lower confidence, like a season outside a loss function's range ([decision 0022](0022-range-of-validity-flag.md)).
3. **The limits are the measured ones:** 4 cells is where the Kenyan median range is still under 6 °C; 6 °C is under the 8.9 °C of cells well inland and above the 5.7 °C three to four cells from the sea. The box edge is not water: cells beyond the box are not counted.

## Why

- **Masking would leave holes on the coasts,** where crops are grown and heat is real; a flag keeps the map whole and says where to doubt it.
- **The range itself is the symptom.** A rule on the range needs no water map, which would be a new source to download.

## Consequences

- About 3.4 % of Kenyan and 0.5 % of Sahel cells carry bit 2; how many carry bit 1 is in the `seasons` stage's report.
- **Heat losses on the coast and around the lakes are likely too high** until the minimum is checked. The check against stations (Meteostat monthly minima) is the next step, and needs Pete's go for its download.

## References

- Hersbach H, Bell B, Berrisford P and others (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society* 146: 1999-2049. <https://doi.org/10.1002/qj.3803> Checked on Crossref, 13 Dec 2026. Cited for the resolution of ERA5. Read: abstract.
- Climate Hazards Center (2025), CHIRTS-ERA5 README: how the minimum is made. See [daily sources](../data/daily-sources.md#references).
