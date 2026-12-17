# 0020 Sowing is 15 days after the usual onset in one-season West Africa, and on it elsewhere

**Status:** Accepted, 10 Dec 2026, built in `calendar`. After the planting-date test of [decision 0019](0019-late-and-failed-starts.md) Pete chose "onset plus delay": a window that starts at the usual rainfall onset plus a delay that grows with the length of the rainy season, fitted to trial dates and published calendars. The fit and its test are below. **The two sources disagreed**, and on that evidence Pete ruled, the same day, for a fixed delay: 15 days in West African cells with one rainy season, none elsewhere. The value of 15 days is **Pending expert review**. On 13 Dec 2026 Pete kept one delay for all annual crops, cassava included, with perennials on windows of their own ([decision 0024](0024-one-sowing-date-for-annual-crops.md)).

## Context

The test of decision 0019 found that field trials are sown later after the rainfall onset where the rains last longer: about on the onset in Kenya's short seasons, 25 days after it where the Sahel run's rains last 90 to 150 days, and 58 days after it where they last longer.

Two records of sowing are at hand:

- **Trial planting dates** in ERA (release 2026.1): rain-fed cereal and legume trials, planting known to within 7 days. 448 planting events at 186 sites and seasons in 15 countries, inside the Kenya and Sahel runs.
- **Published calendars:** the rain-fed planting day of the GGCMI phase 3 crop calendars (Jägermeyr et al. 2021), 0.5°, for maize, sorghum and millet. They are built from national and regional calendars and stand for farmers' practice, coarsely.

For both, the gap is the planting day less the usual onset (the median of the years' onsets) of the nearer rainy season, and the season's length is the median over the years of cessation less onset.

## What was fitted

Sites, not events, were fitted: each site and season counts once, with the median of its gaps. Four rules, the last two by least absolute error:

| Rule | Fitted on all 186 sites |
|---|---|
| None (the calendar as it is) | delay = 0 |
| Constant | delay = 37 days |
| Line | delay = max(0, −42.3 + 0.605 × length) |
| Hinge | delay = 0.605 × max(0, length − 70) |

**Tested on sites the rule did not see.** Each of the 15 countries was left out in turn, the rule fitted on the others, and the error taken at the sites of the country left out. Error is the gap less the delay, in days.

| Region | Sites | No delay: size of error, within 30 days | Hinge: size of error, within 30 days |
|---|---|---|---|
| All | 186 | 46, 33 % | 19, 68 % |
| Kenya run | 51 | 14, 67 % | 18, 63 % |
| Sahel run, rains under 150 days | 78 | 38, 33 % | 19, 77 % |
| Rains of 150 days or more | 69 | 63, 9 % | 27, 52 % |

On trial dates the hinge halves the error outside Kenya, and does no good in Kenya. At the 12 Kenyan sites with rains of 150 days or more the median gap is +35 days; the hinge leaves −33.

By crop, what the hinge leaves (events): maize +1 day, other cereals −13, legumes +5.

## What the calendars say

GGCMI planting day less the usual onset, median by crop area (MapSPAM 2020), by length of the rainy season in days:

| Run, crop | 60 to 90 | 90 to 120 | 120 to 150 | 150 to 180 | 180 to 210 |
|---|---|---|---|---|---|
| Kenya, maize | +11 | −2 | 0 | 0 | +6 |
| Sahel, maize | +10 | +18 | +5 | −19 | −16 |
| Sahel, sorghum | +9 | +14 | +18 | +12 | +24 |
| Sahel, millet | +9 | +21 | +28 | +23 | +39 |

- **The calendars show no delay that grows with the length of the rains.** A line fitted to them is flat: delay = 14 days at every length.
- **For maize the calendars go the other way** where the rains are long: planting on or before the usual onset.
- **Sorghum and millet in the Sahel run** are planted 9 to 39 days after the usual onset, a little later where the rains are longer.

Each rule on the other source:

| Rule | On | Kenya run | Rains under 150 days | Rains of 150 days or more |
|---|---|---|---|---|
| No delay | Calendars (median error, crop area within 30 days) | +1, 86 % | +17, 81 % | +6, 72 % |
| The trials' hinge | Calendars | −15, 48 % | −8, 82 % | −52, 10 % |
| The calendars' 14 days | Calendars | −13, 83 % | +3, 92 % | −8, 60 % |
| The calendars' 14 days | Trial sites (median error, sites within 30 days) | −3, 76 % | +21, 53 % | +44, 23 % |

**The rule that fits the trials puts sowing about 50 days later than the calendars where the rains are long,** and leaves 10 % of the crop area within 30 days of the calendar date. The rule that fits the calendars leaves the trials 44 days late there.

## Reading

- **Where the rains last under 150 days in the Sahel run, both sources agree on a delay of two to four weeks** (trials +25, sorghum +14 to +18, millet +21 to +28).
- **In Kenya both agree on no delay,** or a few days.
- **Where the rains last 150 days or more, the sources disagree by about 50 days.** A likely reason, not tested here: a trial is sown to a plan, often in the middle of a long rainy season when rain is surest, while calendars record when farmers sow. The crop also differs: trial maize in the Sahel run was sown 54 days after the onset, and the calendars put maize on or before it.
- **Trial dates are not farmers' dates.** The pipeline's windows stand for farmers' crops.

## Decision

1. **Sowing is 15 days after the usual rainfall onset in West African cells with one rainy season. Elsewhere it is on the usual onset** (Pete's ruling: a fixed 15 days in West Africa). Kenya is unchanged.
2. **A West African cell with one rainy season** is a cell between 18° W and 25° E and 4° and 20° N whose rainfall regime, in the `onset` stage, is one season a year (decision 0011). It is the same box and the same test as for the photoperiod and Sahel rules of [decision 0017](0017-first-calendar.md).
3. **The window starts at sowing.** The cycle, the heat window and the maturity class are counted from it. The calendar stores both the usual onset and the day of sowing.
4. **The rainfall onset of each year still gives the flags** for a late start and a failed season ([decision 0019](0019-late-and-failed-starts.md)). They are counted from the usual onset, not from sowing.
5. **Fifteen days** is the delay both sources support where the Sahel run's rains last under 150 days (trials +25; calendars +14 to +18 for sorghum and +21 to +28 for millet), and the calendars support where they last longer. It is close to the flat 14 days fitted to the calendars of both runs.

**Why the trials' rule was not taken.** Trial dates are not farmers' dates. The rule fitted to them puts sowing about 50 days later than the calendars where the rains are long, and overshoots by 33 days at Kenya's long-rain sites, which are trials too.

## Consequences

- **Windows in one-season West Africa start 15 days later,** so the weeks of heat and dry weather a crop is judged on move by as much. The trials' rule would have moved them by up to two months where the rains are long.
- **The maturity classes of [decision 0018](0018-maturity-classes.md) depend on it:** a later start leaves less of the rains, so a shorter class fits.
- **The end of the rains in the pipeline falls early.** It is the day the rain falls back below its yearly mean rate (Dunning et al. 2016), not the end of the growing period: the usual rainy season is 55 days at Embu and 49 at Machakos. A delay and a class both lean on it.

## Not decided

1. Whether the delay should differ by crop: the calendars put maize earlier than sorghum and millet. Settled 13 Dec 2026 ([decision 0024](0024-one-sowing-date-for-annual-crops.md)): one delay for all annual crops, cassava included.
2. Whether the delay should apply in southern Africa and the other one-season regions, which no run covers yet.
3. Farmers' planting dates from surveys (LSMS-ISA) could replace trial dates in the fit. They need a registration. Open, not requested.

## Rerun

```bash
CC4A_HAZARDS_DATA=$PWD/data uv run --with pyarrow --with pandas --with rasterio \
    --with matplotlib --with xarray --with netcdf4 python scripts/fit_sowing_delay.py \
    ERA_COMPILED.parquet GGCMI_DIR SPAM_PHYS_AREA.csv runs/kenya.yaml runs/sahel.yaml
```

`ERA_COMPILED.parquet` as in decision 0019. `GGCMI_DIR` holds the rain-fed files of Zenodo record 5062513. `SPAM_PHYS_AREA.csv` is `spam2020V1r2_SSA_A_TA.csv` of MapSPAM 2020.

## References

- Jägermeyr J, Müller C, Ruane AC, Elliott J and others (2021): see [decision 0011](0011-season-starts.md). Not read; cited for the crop calendars.
- Dunning et al. (2016): see [decision 0011](0011-season-starts.md).
- ERA release 2026.1: the compiled table of the Evidence for Resilient Agriculture dataset, read and not changed. Rosenstock T.S. et al., *Evidence for Resilient Agriculture Dataset*, Harvard Dataverse, doi:10.7910/DVN/C3YBNN; CC BY 4.0 ([licence register](../data/licences.md)). The planting-event counts and fitted delays above are derived from it and published with attribution (Pete, 16 Dec 2026: "Public, attribute").
