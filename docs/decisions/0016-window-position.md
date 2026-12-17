# 0016 Where a season window sits: the usual onset, not each year's

**Status:** Accepted, 9 Dec 2026. Pete chose the mean onset for the position of a season window, with each year's onset kept for drought. It settles item 2 of [decision 0011](0011-season-starts.md). Which statistic stands for the usual onset (point 2) is proposed and **Pending expert review**. Not built.

## Context

A season window is the season start plus the crop's cycle length (decision 0004). [Decision 0013](0013-cycle-length-annual-crops.md) fixes the length per cell. The `onset` stage gives an onset for every cell and year, so the start could move each year with the rains, or stay at the cell's usual date.

**How much the onset moves** between years in a cell, over the land cells with an onset in at least 20 years (all cells counted equally, 1982 to 2024):

| Run | Season | Standard deviation | 10th to 90th percentile | More than 20 days from the median | No onset |
|---|---|---|---|---|---|
| Kenya | First | 20 days | 48 days | 34 % of season-years | 7 % |
| Kenya | Second | 22 days | 50 days | 27 % | 21 % |
| Sahel | First | 16 days | 39 days | 21 % | 1 % |

A window that follows each year's onset would move by about seven weeks between an early and a late year, and would have no start in a year when the rains did not begin.

**The onset shows no strong trend.** By least squares, the median cell's onset moves by 0 to −2 days a decade; 11 to 21 % of cells have a trend beyond 5 days a decade.

Rerun:

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/onset_spread.py runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run python scripts/onset_spread.py runs/sahel.yaml
```

**What farmers do** is in the research note [Sowing dates and cycle length](../research/sowing-and-cycle-length.md#1-sowing-against-rainfall-onset). In short: across six LSMS-ISA countries, planting moved 0.6 to 0.7 days for each week the onset was later (Kim Taveras 2025); in south-west Niger most sowings followed a wet spell (Marteau et al. 2011); in Kenya most farmers planted within 20 days of a modelled start of season (Krell et al. 2022). No study tests how far a window should move with the onset.

## Decision

1. **A season window sits at the cell's usual onset.** It has the same dates every year in a cell, and different dates in different cells. Heat, degree days and the drought window of annual crops are all summed over it.
2. **The usual onset is the median of the years' onsets** in the cell, over the years in which a season began. The same holds for the usual cessation, which the photoperiod rule of decision 0013 needs.
3. **Each year's onset stays in the drought hazard.** A late onset and a season that did not begin are information about drought in that year. How they enter it is item 4 of decision 0011, still open.
4. **One sensitivity run places the windows at each year's onset,** to show how many tiers change. Years without an onset use the usual onset.
5. **For the window of degree days** ([decision 0015](0015-degree-days.md)): sowing is the usual onset, and the window of Lobell et al. (2011) runs from it to 150 days later.
6. **Perennial crops** ([decision 0014](0014-perennial-windows-second-pass.md)) follow the same rule: where a window is written from an onset or a cessation, it is the usual one.

## Why

- **A late start then counts as drought.** With a fixed window, the dry weeks before a late onset fall inside the window. With a moving window they fall outside it, and a late season looks like a normal one that started later.
- **A failed season still has a window.** In 7 % of first-season years and 21 % of second-season years in Kenya no season began. A moving window has nothing to start from in those years.
- **Heat is compared like with like.** A fixed window covers the same weeks every year, so a difference between years is weather. A moving window slides into other weeks, and the timing of the rains leaks into the heat measure. The Kenya heat check showed that a window a month off falls in different weather.
- **Farmers follow the year's onset only weakly,** on the largest evidence found, though that evidence is one unreviewed paper and the Niger study points the other way.
- **The median, not the climatological start.** The `onset` stage also stores the start of the season in the mean annual cycle (`mean_start`). The median of the years' onsets is later: by 14 days in Kenya's first season and 6 days in the Sahel, with more than 10 days between them in 77 % of Kenya's cells. Calendar planting dates fall on the median of the years' onsets in Kenya (the data check of the research note), so the median is used.

## Consequences

- **The `calendar` stage is a table per cell and crop,** not per year: usual onset, length, usual cessation.
- **In a year when farmers did wait, crop stages fall later than the window says,** typically by about 20 days. That matters most for the short stage windows of heat. The sensitivity run measures it.
- **Windows are the same for every year of the record.** If the onset drifts, one median over 1982 to 2024 is too late at one end and too early at the other. The trend found is small; it should be looked at again for the Africa run.

## Not decided

1. Whether the usual onset should be the median, the mean, or the climatological start. The median is the default here.
2. How a late onset and a failed season enter the drought hazard (decision 0011, item 4).
3. The cut-off of the harmonic ratio (decision 0011, item 1).
4. Whether dry sowing in the Sahel, two to five weeks before the onset in the FAO sowing windows, needs an earlier start there.

## References

DOIs were checked on Crossref on 8 Dec 2026 by the research session; "Read" is what that session read.

- Dunning CM, Black ECL, Allan RP (2016): see [decision 0011](0011-season-starts.md).
- Kim Taveras I (2025). *Shifting seasons* (job market paper, 24 Nov 2025, author's copy). No DOI. Not peer reviewed. Read: full text.
- Krell N, Davenport F, Harrison L, Turner W and others (2022). Using real-time mobile phone data to characterize the relationships between small-scale farmers' planting dates and socio-environmental factors. *Climate Risk Management* 35: 100396. <https://doi.org/10.1016/j.crm.2022.100396> Read: abstract only.
- Lobell et al. (2011): see [decision 0015](0015-degree-days.md).
- Marteau R, Sultan B, Moron V, Alhassane A and others (2011). The onset of the rainy season and farmers' sowing strategy for pearl millet cultivation in Southwest Niger. *Agricultural and Forest Meteorology* 151: 1356-1369. <https://doi.org/10.1016/j.agrformet.2011.05.018> Closed. Read: abstract only.
