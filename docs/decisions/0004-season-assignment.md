# 0004 Season assignment

**Status:** Partly accepted. The first four points were decided on 19 Nov 2026. The rest is proposed.

## Context

Hazard is counted over a crop's growing season, so the pipeline needs to know when each season is, and how production splits between seasons where there are two. The sources disagree. Satellite phenology (JRC ASAP) gives one or two seasons per pixel. MapSPAM 2020 gives harvested and physical area, whose ratio is constant within each reporting unit and does not follow rainfall or phenology.

## Decision

Accepted:

1. MapSPAM 2020 fixes how much is produced each year. Calendars decide when, never how much.
2. Drought is the season rainfall total below the crop's limit. Heat is the count of days above a threshold, at three severities.
3. Where phenology shows two seasons and MapSPAM implies one, the hazard is averaged over the two seasons.
4. Observed climate first; projections later.

Proposed:

5. Probability is computed per season, then combined with a weight per season. The weights sum to one.
6. A season window is the season start plus the crop's cycle length, not the end of greenness.
7. The second-season weight comes from, in order: regional statistics; national statistics; MapSPAM's national total where it agrees with statistics; a default where nothing is measured.
8. A second season that is not rain-fed (residual moisture, wetland, irrigation) is flagged, and the rainfall drought index is not applied to it.
9. Each cell carries flags that say which rule set its seasons and weights.

## Consequences

- The season calendar is a dataset in its own right, with start, length, weight and flags per cell and crop.
- Results in places with a default weight carry more uncertainty, and a sensitivity run with a second default is part of each release.
- The source of crop cycle lengths is still to be chosen.
