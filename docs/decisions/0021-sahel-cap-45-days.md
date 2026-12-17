# 0021 The Sahel's fixed sorghum and millet lengths are cut at 45 days after the rains

**Status:** Accepted, 11 Dec 2026, built in `calendar`. Pete chose to align the cap with the maturity classes: "Yes align to 45". It supersedes one number in [decision 0013](0013-cycle-length-annual-crops.md): the cap of the Sahel's fixed lengths moves from 15 to 45 days after the usual end of the rains. The 45 days are **Pending expert review**, as in [decision 0018](0018-maturity-classes.md).

## Context

Decision 0013 gives sorghum and pearl millet in the Sahel (one rainy season, under 600 mm a year) a fixed length: 95 and 90 days in the calendar, cut short where they would mature more than 15 days after the usual end of the rains, and never below 60 days.

Two changes since then pushed that cap into play:

- **Sowing moved 15 days later** in one-season West Africa ([decision 0020](0020-sowing-delay.md)), while the end of the rains stayed where it was.
- **Maize classes are fitted to the end of the rains plus 45 days** (decision 0018). The pipeline's end of the rains falls about 60 days before ASAP's end of the green season; FAO (1996) adds 20 days of stored soil water after a later end of the rains.

So the same rainy season allowed maize 45 days after the rains and sorghum and millet 15.

## Decision

1. **The fixed Sahel lengths are cut short where they would mature more than 45 days after the usual end of the rains.** The same allowance as the maturity classes; one setting in the code (`FIT_PAST_END`).
2. **Everything else in the Sahel rule stays:** 95 days for sorghum, 90 for pearl millet, never below 60 days, cells with one rainy season under 600 mm between 18° W and 25° E and 4° and 20° N.
3. **A water balance is the later fix** for the end of the season, for all crops at once (decision 0018, not decided 1).

## What it gives

Sahel run, 55,765 cells under the Sahel rule, sowing 15 days after the usual onset:

| Days allowed after the rains | Sorghum (95 days): cut short, median, 5th to 95th percentile | Pearl millet (90 days): cut short, median, 5th to 95th percentile |
|---|---|---|
| 15 (decision 0013) | 59 %, 92 days, 64 to 95 | 43 %, 90 days, 64 to 90 |
| 30 | 20 %, 95 days, 79 to 95 | 14 %, 90 days, 79 to 90 |
| 45 (built) | 5 %, 95 days, 94 to 95 | 3 %, 90 days, 90 to 90 |

At Niamey sorghum is 95 days and pearl millet 90. The photoperiod rule (600 to 1,100 mm) is not affected: it is set by the end of the rains, not capped by it.

## Why

- **One rule for every crop.** A crop that grows on stored soil water after the rains does so whatever the crop.
- **The 15 days were set before sowing moved.** With sowing on the onset they cut 20 % of sorghum cells; with the delay, 59 %.

## Consequences

- **Sahel sorghum and millet keep almost their full length,** so their heat and drought windows run later into the dry weeks after the rains.
- **The calendar's stage version is 4.** Kenya's values are unchanged; its calendar has a new key only because the version is part of it.

## Rerun

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards calendar runs/sahel.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/sahel_fixed_allowance.py runs/sahel.yaml 15 30 45
```

The second command reads the calendar of the run; its 15-day row is what decision 0013 gave.

## References

- FAO (1996) and the ASAP comparison: see [decision 0018](0018-maturity-classes.md).
