# 0015 Degree days from daily minimum and maximum temperature

**Status:** Proposed, built, 9 Dec 2026. Pete asked for degree days worked out from daily minimum and maximum temperature, not from the maximum alone. The basis for maize is his ruling in the CC4A evidence work (its decision 0014, a draft). Pete accepted point 5 on 9 Dec 2026: minimum temperature is corrected by the same offset as the maximum. Point 5 is superseded by [decision 0027](0027-minimum-temperature-offset.md) (Pete, 15 Dec 2026: "Separate offset") where a run sets `tmin_correction`: a station check found the minimum about 2 °C too warm after the shared offset. The rest of how it is built here is proposed: the closed form, the stage of its own and what the cube stores. Built so that it can be tested; built does not mean accepted.

## Context

The CC4A evidence work now sets severity tiers from predicted loss: a hazard measure for the season goes through a crop's loss function, and the predicted loss falls in a band. For heat, the loss functions are slopes per degree day. The maize slope comes from Lobell et al. (2011): about 1 % of yield for each degree day above 30 °C under good rain-fed conditions, 1.7 % under drought.

A slope holds only for degree days counted the way its source counted them. Lobell et al. (2011) take hourly steps, interpolate each hour's temperature between the day's minimum and maximum "with a sin curve" (Methods, equation 2, as read by the evidence work), and sum the hours above 30 °C, from sowing to 150 days after it. That counts the warm hours of a day. The measure used so far in checks of the cube, the day's maximum less the base, counts the whole day at its hottest. The evidence work found it about six times larger.

Until now the pipeline held no minimum temperature: the daily copy has rainfall and maximum temperature, and the dekadal cube has hot-day counts and sums of the maximum. [Decision 0013](0013-cycle-length-annual-crops.md) also needs the daily mean, for thermal time.

## Decision

**1. One sine wave a day, in closed form.** Temperature within a day follows one sine wave between the day's minimum and maximum. The degree days of the day above a base are the mean, over the day, of the temperature above the base. With `m` the mean of minimum and maximum and `w` half their difference:

- minimum at or above the base: `m − base`;
- maximum at or below the base: 0;
- otherwise `((m − base) × (π/2 − t) + w × cos t) / π`, with `t = arcsin((base − m) / w)`.

No hours are sampled, so the result does not depend on when in the day the maximum falls. The code is `cc4a_hazards.degree_days`.

**2. The cube stores degree days above each base, summed per dekad.** The bases are a run setting, `degree_day_bases_c`. Degree days add up over days, so a window is a sum of dekads, as for every other variable of the cube ([decision 0002](0002-dekadal-cube.md)). They are computed from the daily copy: they cannot be derived from dekadal sums of temperature.

**3. Degree days between two temperatures are a difference.** Those between 8 and 30 °C are the degree days above 8 less those above 30, which is the second measure of Lobell et al. (2011), degree days from 8 to 30 °C. One list of bases serves the heat loss functions and crop development.

**4. The bases in the run files** are 8 and 10 °C (crop development, decision 0013) and 30, 32.5, 35 and 36 °C. The evidence work asked for 30 (maize and rice), 32.5 (sorghum) and 36 °C (pearl millet), with 35 °C as an option.

**5. Minimum temperature is corrected by the same offset as the maximum (accepted).** [Decision 0010](0010-correcting-the-temperature-level.md) corrects the level of maximum temperature cell by cell. The source makes its minimum as the maximum less a daily range, so an offset in the maximum is in the minimum too ([daily sources](../data/daily-sources.md#what-an-independent-study-found)). Subtracting the offset from both keeps the source's daily range.

**6. Minimum temperature has a stage of its own,** `acquire-tmin`, which writes `tmin.zarr`. The daily copies made before minimum temperature was needed keep their keys, and so do the offset layers and onset cubes built on them. Only `dekads` is rebuilt. The stage runs the same checks as `acquire` and compares the cells that hold minimum temperature with those that hold the maximum.

**7. The cube also stores the sum of minimum temperature** (`tmin_sum`) and its count of valid days, so that the mean temperature of any window can be read from it.

**8. Storage.** Degree days are stored as whole hundredths in 16 bits: a season's degree days above 30 °C can be below 2, so tenths are too coarse. A dekad with no day holding both temperatures has no value.

## Why

- **It matches how the slopes were fitted.** Every degree-day slope the evidence work uses comes from a study that built its degree days from minimum and maximum temperature, by the hour or by a daily sine curve.
- **The closed form is the hourly sum without the sampling.** Sampled at 24 hours, the same sine wave gives degree days within 0.02 of the closed form on any day (minimum 0 to 20 °C below a maximum of 15 to 45 °C, base 30 °C). The test `test_hourly_sampling_gives_nearly_the_same_degree_days` holds this.
- **One temperature source.** Minimum temperature comes from CHIRTS-ERA5, the same pinned store and grid as the maximum. No second source enters the pipeline.
- **A sum per dekad keeps the cube's one rule:** any window, placed anywhere, is a sum of stored steps.

## Consequences

- **Every dekadal cube is rebuilt** under a new key. Cubes built before stay on disk under their old keys.
- **A run needs the `tmin` source.** Without it `acquire-tmin` and `dekads` stop with a message.
- **A change of bases rebuilds `dekads` only,** from the copies on disk.
- **The window is not set here.** Lobell et al. (2011) sum from sowing to 150 days after it. Windows are the `calendar` stage's, and where a window sits against the rainfall onset is still open ([decision 0011](0011-season-starts.md), item 2).
- **Loss and tiers are not computed here.** Applying the loss functions and the loss bands belongs to the `seasons` and `probability` stages.

## Not decided

1. **The level of minimum temperature.** No station check of CHIRTS-ERA5 minimum temperature has been made. In Lobell et al. (2011) minimum and maximum are both interpolated from stations, so each is measured; here the minimum is derived from the maximum and a modelled daily range. For the sibling product CHIRTS-daily, Parsons et al. (2022) found the minimum too warm at all eight of their African stations, by more than the maximum. If the daily range of the source is too small, degree days above a high base are too low and those above a low base too high.
2. **The degree-day basis for crops other than maize.** Pete has ruled on maize only.
3. **The shape of the curve.** The Methods of Lobell et al. (2011) name a sine curve between minimum and maximum and say nothing more about it (no asymmetry, no next day's minimum). One symmetric sine wave a day is the plain reading; the evidence work checked it against an hourly sum and found at most 0.015 degree days a day between them.
4. **More bases,** when the evidence work asks for them.

## References

The DOI was checked on Crossref on 9 Dec 2026.

- Lobell DB, Bänziger M, Magorokosho C, Vivek B (2011). Nonlinear heat effects on African maize as evidenced by historical yield trials. *Nature Climate Change* 1: 42-45. <https://doi.org/10.1038/nclimate1043> Closed. **Read for this record: abstract only** (the slopes of 1 % and 1.7 % per degree day above 30 °C). The Methods and Supplementary Information were read in full on 9 Dec 2026 by the CC4A evidence work, which reported equation 2, the hourly sine interpolation, the 150-day window and the station temperatures; see its decision 0014 (repository CC4A-SSA/evidence, `docs/decisions/0014-loss-defined-severity-tiers.md`).
- Parsons et al. (2022): see [the daily sources](../data/daily-sources.md#references).
