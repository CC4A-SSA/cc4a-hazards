# 0002 Dekadal cube that sums

**Status:** Proposed, 20 Nov 2026.

## Context

The first two indices are a season rainfall total and a count of hot days in the season. Season windows will change as the calendar is refined, a crop can have two seasons, and thresholds differ by crop and severity. Going back to 45 years of daily data for each change is slow.

## Decision

Reduce daily data once to dekads (ten-day steps, 36 a year) and store:

- the rainfall sum per dekad;
- per dekad, the count of days with maximum temperature above each threshold in a ladder.

Both add up over time. A season index for any window and any threshold on the ladder is a sum of dekadal slices.

## Consequences

- Changing a calendar or a threshold needs no daily data.
- The ten-day step matches the calendar index of the ASAP phenology, which gives season starts in dekads.
- Season windows are resolved to ten days, not one.
- A threshold must be on the ladder. The ladder is a run setting; the values used for results need a documented source.
- Indices that depend on the order of days (dry spells, heat waves) do not fit and need their own reduction.
- Stored size and build time are to be measured in phase 1.
