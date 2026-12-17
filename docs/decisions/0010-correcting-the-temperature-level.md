# 0010 Correcting the level of the temperature source

**Status:** Proposed, 24 Nov 2026. That the level is corrected was decided on 24 Nov 2026: correcting it was chosen over a heat measure relative to each place, which was rejected. How the correction is estimated is proposed here. It was tested as scripts, and is built as the `tmax-offset` stage (25 Nov 2026) so that it can be run; built does not mean accepted.

## Context

CHIRTS-ERA5 daily maximum temperature is right on average over most of sub-Saharan Africa and wrong in a few places: about +3 °C in Kenya, about −2 °C in Namibia, about +1 °C in a belt through Chad, Sudan, Uganda and Mozambique ([daily sources](../data/daily-sources.md#across-sub-saharan-africa)). The error is in the product's long-term level, not in its day-to-day weather or its trend ([level or warming?](../data/daily-sources.md#level-or-warming)). The heat hazard compares daily maxima with crop thresholds that are absolute temperatures a few degrees apart, so the level has to be right.

The offset is known at 634 stations. A correction needs it in every cell.

## Decision

**What is corrected.** The daily maximum in each cell is shifted by one amount, the estimated offset of that cell: corrected = source − offset. Day-to-day variation and trend are left as they are. This is the simplest form of bias correction, a shift of the mean (often called linear scaling). The climate services of several African countries (ENACTS) correct reanalysis temperature in the same spirit, with adjustment factors from station climatologies applied to the whole daily series before merging with stations (Dinku et al. 2022; Siebert et al. 2019). The shift is the same in every month of the year: a monthly shift was tested and gains almost nothing away from stations (*One shift, not one per month*, below).

**How the offset is estimated in a cell: regression-kriging** (Hengl et al. 2007). Two parts, added:

1. *A regression* of the station offsets on values known for every cell: latitude, longitude; from the sources, 2015 to 2024, the cell's mean daily maximum and minimum, the range of its monthly means, the spread of its daily maxima, its mean daily range, its yearly rainfall and its share of rain days; from the ETOPO 2022 relief model, the cell's height, the roughness of the ground around it and the distance to the sea. Ridge regression on standardised values, penalty chosen by cross-validation. The station's height less its cell's height is also included, so that a station on a hill does not bias the fit, and is set to 0 when estimating for a cell. Hengl et al. (2012) and Kilibarda et al. (2014) map daily temperature with much the same covariates.
2. *Kriging of what the regression leaves*: a Gaussian process with a Matérn covariance (smoothness 1.5) and a noise term, fitted to the regression's errors at the stations. Fitted on all 634 stations, the spatial part has a standard deviation of 0.68 °C and a range parameter of about 330 km; the noise term, which no map can reproduce, has a standard deviation of 0.82 °C. Near stations the estimate follows them; far from any station it falls back to the regression.

The estimate is **one value per 5 km cell and changes smoothly between stations**: the regression follows the cells' own values and the kriging is a smooth surface. Nothing in it is set by squares or other blocks. The same kriging gives a **standard error for every cell**, to be published with the correction. It leaves out the noise term, which belongs to a station and not to a cell.

**How it is judged.** On stations left out, three ways: at random (ten folds), in 3 by 3 degree squares (ten folds), and a whole country at a time. Random folds flatter a method that copies neighbours, because stations are clustered (Roberts et al. 2017; Ploton et al. 2020; Meyer and Pebesma 2022). Held-out squares are the main measure here. They may be too harsh where stations are clustered unevenly (Wadoux et al. 2021), so they are read as a cautious bound. The squares are only a way of choosing which stations to hide; they play no part in the estimate. A second test does without them: each station is estimated from all stations farther away than an exclusion radius (a buffered leave-one-out, Roberts et al. 2017).

### Results

Typical error (root mean square) of the estimated offset at stations left out, °C. Rerun with the commands under *Tools*.

| Method | Squares: all 634 | Squares: Kenya 24 | Squares: Namibia 20 | Countries: all | Countries: Kenya |
|---|---|---|---|---|---|
| No correction | 1.31 | 3.26 | 2.32 | 1.31 | 3.26 |
| Distance-weighted mean of stations within 300 km | 1.17 | 1.49 | 1.76 | 1.40 | 2.79 |
| Regression only | 1.07 | 2.13 | 1.91 | 1.17 | 2.31 |
| Regression, errors spread by distance | 1.08 | 1.22 | 1.38 | 1.26 | 2.12 |
| Gradient-boosted trees | 1.09 | 1.85 | 1.43 | 1.23 | 2.36 |
| Trees, errors spread by distance | 1.06 | 1.51 | 1.39 | 1.25 | 2.23 |
| **Regression-kriging** | **0.99** | 1.46 | 1.35 | **1.15** | 2.21 |

Each station estimated from the stations beyond an exclusion radius, regression-kriging, RMSE °C:

| Radius | All 634 | East 195 | Kenya 24 | Namibia 20 |
|---|---|---|---|---|
| No correction | 1.31 | 1.67 | 3.26 | 2.32 |
| 0 km (plain leave-one-out) | 0.87 | 0.91 | 1.18 | 0.94 |
| 50 km | 0.95 | 1.06 | 1.27 | 1.26 |
| 100 km | 0.96 | 1.07 | 1.37 | 1.26 |
| 200 km | 1.00 | 1.11 | 1.50 | 1.42 |
| 400 km | 1.06 | 1.23 | 1.92 | 1.93 |

- Regression-kriging is best for Africa as a whole under every spatial test, and close to the best in Kenya and Namibia. Trees do not beat a linear regression, so the simpler model is kept.
- The error grows smoothly with distance from the nearest station. The squares sit between the 100 and 200 km radii.
- Its standard errors are honest for Africa as a whole: 93 % of held-out stations fall within 1.96 standard errors in the square folds (95 % expected). In Kenya and Namibia they are too small (79 % and 80 %).
- No single value explains much. In the regression the largest weights are on the cell's height, its mean minimum, its mean maximum and the spread of its daily maxima. The regression explains 37 % of the variance between stations.

### One shift, not one per month

The level of the product is built month by month, so the offset could differ by calendar month. At 286 stations with WMO normals for 1991 to 2020, a station's largest monthly offset exceeds its smallest by 1.4 °C at the median. This was tested with the monthly means of 2015 to 2024 at the combined stations (49,429 station-months from 634 stations).

- **The monthly pattern is real at a station.** Worked out from the odd years and judged on the even years, and the other way round, a shift per month beats a single shift at 83 % of 381 stations (median error 0.59 against 0.71 °C), and the pattern from one half of the years matches the other's (median correlation over the months 0.78). It is small: a standard deviation over the months of 0.44 °C at the median.
- **It cannot be carried to places without stations.** Estimating each month's offset at stations held out in 3 by 3 degree squares (457 stations with every month in at least three years):

| Method | All (457) | East (108) | Kenya (19) | Namibia (13) |
|---|---|---|---|---|
| No correction | 1.40 | 1.86 | 3.23 | 2.26 |
| One shift per cell | 1.10 | 1.14 | 1.42 | 1.60 |
| One shift, plus each month's departure kriged | 1.07 | 1.12 | 1.42 | 1.55 |
| Each month estimated on its own | 1.08 | 1.14 | 1.44 | 1.54 |

- **It does not follow the source's own seasonal cycle** (correlation −0.07 over stations and months), so it cannot be predicted from the source either.

A monthly correction would gain 0.03 °C at held-out stations, nothing in Kenya,, for twelve layers in place of one. One shift per cell is proposed. The question can be reopened when denser station data, TAHMO's for instance, make the local pattern mappable.

### Checking the stations against each other

Guidance on station quality control is consistent on two points. Suspect values are flagged and kept, not deleted (WMO 2018; WMO 2021). And a station is checked against other stations of similar height and climate, through a spatial consistency or neighbour test (Durre et al. 2010; Dunn et al. 2012; Lussana et al. 2010; Båserud et al. 2020). WMO (2021) warns that checking against a model flags correct observations wherever the model is wrong. No source found supports dropping stations because they disagree with a gridded product, and here that disagreement is the quantity measured.

So the stations are checked against each other: each station's offset is compared with what the regression-kriging of all other stations estimates there, in standard errors. Of 634 stations, 7 differ by more than 3 standard errors (about 2 would be expected by chance) and 11 by more than 2.5. Most are in South Africa, four of them on the coast (Ysterplaat in Cape Town, Port Nolloth, Langebaan, Grahamstown), where a 5 km cell mixes land and sea; the others are Royal Natal National Park, Piggs Peak in Eswatini and Dire Dawa in Ethiopia. None is in Kenya; Lodwar comes nearest, 2.7 standard errors cooler than its neighbours suggest. The flags are for a look at the records. No station is removed.

Before this, stations were already screened on their own data: daily values the archive marks as not credible are dropped, and a station is used only if it follows the source's month-to-month or day-to-day variation (correlation at least 0.5) over at least 24 months or 730 days ([daily sources](../data/daily-sources.md#against-weather-stations)).

### Kenya

The `tmax-offset` stage, run for the Kenya box (33,241 land cells) on all 634 stations: median offset +2.0 °C, 5th to 95th percentile +0.2 to +3.5 °C; standard error of a cell's correction 0.27 to 0.58 °C, lowest around the western highland stations and highest in the north-west and the far east, away from stations. Given the coverage in Kenya above, these standard errors are too small and are read as a lower bound. At the stations in the box the values the stage works out equal those of the station table exactly.

What the correction does to the dekadal cube, 2015 to 2024, mean over the box's land cells: days a year above 30 °C fall from 251 to 208, above 35 °C from 112 to 45. In the cell of Kisumu, days above 30 °C in the ten years fall from 3,284 to 1,422; the station (NOAA daily maxima, which miss days) reported 882.

### Location embeddings: tried, not taken

SatCLIP (Klemmer et al. 2025) turns a latitude and longitude into 256 numbers learned by matching places with Sentinel-2 imagery; its authors include air temperature among the tasks it helps. Two of its pretrained models were tried, a broad one (L10) and a finer one (L40): as the only values describing a cell, and added to the cell values above, all 256 at once or as 16 principal components. RMSE of regression-kriging at held-out stations, °C (`embedding_offsets_test.py`):

| Values describing a cell | Squares: all | Squares: Kenya | Countries: all | Countries: East | Countries: Kenya |
|---|---|---|---|---|---|
| Cell values (as above) | 0.99 | 1.45 | 1.15 | 1.32 | 2.21 |
| SatCLIP L10 alone | 1.20 | 1.73 | 1.83 | 2.56 | 2.44 |
| Cell values and SatCLIP L10 | 1.09 | 1.36 | 1.53 | 1.81 | 1.44 |
| Cell values and 16 components of L10 | 1.00 | 1.37 | 1.21 | 1.31 | 2.20 |
| Cell values and SatCLIP L40 | 1.02 | 1.32 | 1.21 | 1.38 | 1.78 |
| Cell values and 16 components of L40 | 0.99 | 1.44 | 1.15 | 1.32 | 2.10 |

Over Africa no version beats the cell values alone. Some improve Kenya, the full L10 set much so with the whole country held out (2.21 to 1.44 °C), but the same set is worse for East Africa as a whole (1.32 to 1.81) and for Africa (1.15 to 1.53). A gain in one country paid for by losses around it is a fit to chance, not to something the embeddings know. This fits how SatCLIP works: its numbers are a learned function of the coordinates alone, so they add a way of describing position, which the kriging already does, rather than new information about the cell. Embeddings computed from each pixel's own imagery (such as Google's AlphaEarth Foundations) would be a different test; not done.

The embeddings are not used.

## Consequences

- **In Kenya the correction takes the typical error from about 3.3 °C to about 1.2 to 1.5 °C**; Namibia from 2.3 to about 1.3. Over Africa as a whole, from 1.3 to 1.0.
- **About 0.8 °C of the offset at a station is noise that no map reproduces**: the difference between a point and a 5 km cell, siting, and errors in station records. A correction cannot and should not copy it.
- **The correction is only as good as the stations near it.** With a whole country held out, the estimate for Kenya barely improves (3.3 to 2.2 °C). Cells far from stations fall back to the regression, which explains little. More stations where the offset is large help most: the TAHMO request is for this.
- **The standard error is too small where the offset is large**, because one covariance is fitted for all of Africa. A cell's flag should not rest on it alone there.
- **Not independent.** Stations reporting through the international exchange may also be among those behind the product's climatology. That does not harm a correction; it does mean the stations checking the correction are not independent of the product.
- **Minimum temperature** of the same product is used as a covariate. It carries its own offset, which does not matter for its use as a predictor.
- **Built as a stage**, described below.

## How it enters the pipeline

- **A stage of its own, `tmax-offset`**, between `acquire` and `dekads`. It fits the model on the station table, works out the thirteen values for every cell of the run's box, and writes `tmax_offset.zarr`: `offset`, `se` (the cell's correction) and `se_station` (a station in the cell). Its provenance record keeps what was fitted.
- **The station table is an input, pinned by its SHA-256** in the run settings (`tmax_correction`), and kept under `inputs/` in the data root, not in git. A changed table gives a new stage key. It is made by `scripts/station_covariates.py`.
- **One piece of code works out the values** for the stations (in that script) and for the cells (in the stage). At the stations inside a run's box the stage compares the two and stops if they differ beyond a small tolerance: the table was then made with other sources, years or code.
- **`dekads` subtracts the offset**, rounded to whole tenths, from every day's maximum before it sums, takes the largest value or counts hot days. The daily copy stays a faithful copy of the source, so the correction can change without copying the sources again.
- **Without `tmax_correction`** the offset is 0 on land, and the store says so.
- **The relief model** is read from NOAA's server as plain text, a box at a time, with retries; a transfer that comes back empty stops the stage. The nearest sea is looked for over the whole of Africa, on every third pixel.
- **New dependencies:** scikit-learn and SciPy.

## Not decided

1. **A covariance per region**, so that standard errors are right in East Africa and Namibia.
2. **Where to stop trusting the estimate.** Cells unlike any station in their covariates, or far from all stations, could be flagged with the area of applicability of Meyer and Pebesma (2021).
3. **Stations from outside the international exchange**, TAHMO first, would enter the fit if their terms allow a derived product.
4. **What to do with the stations the neighbour check flags.** Their records are to be looked at; a refit without them would show whether they matter.

## Tools

```bash
uv run python scripts/station_covariates.py runs/kenya.yaml \
    data/reports/tmax_offsets_combined_2015_2024.csv data/reports/station_offsets_2015_2024.csv
uv run python scripts/model_tmax_offsets.py \
    data/reports/station_offsets_2015_2024.csv data/reports/tmax_offset_models.csv
uv run python scripts/buffered_loo_offsets.py \
    data/reports/station_offsets_2015_2024.csv data/reports/neighbour_check.csv
uv run python scripts/tmax_offset_months.py runs/kenya.yaml \
    data/reports/tmax_offsets_combined_2015_2024.csv GLBD_DIR data/reports/tmax_offset_months.csv
uv run python scripts/monthly_offset_tests.py \
    data/reports/station_offsets_2015_2024.csv data/reports/tmax_offset_months.csv
uv run --with torch --with einops --with sympy python scripts/satclip_embeddings.py \
    SATCLIP_REPO CHECKPOINT data/reports/station_offsets_2015_2024.csv data/reports/satclip_l10.csv
uv run python scripts/embedding_offsets_test.py \
    data/reports/station_offsets_2015_2024.csv data/reports/satclip_l10.csv data/reports/satclip_l40.csv
# The Kenya layer: the stage, then the map
CC4A_HAZARDS_DATA=$PWD/data uv run cc4a-hazards tmax-offset runs/kenya.yaml
CC4A_HAZARDS_DATA=$PWD/data uv run --with matplotlib python scripts/offset_map.py \
    runs/kenya.yaml data/reports/station_offsets_2015_2024.csv data/reports/offset_map.png
```

`SATCLIP_REPO` is a clone of <https://github.com/microsoft/satclip> (MIT licence; commit `f02e1cddd49a4322b3667cfc6a936f766cde6456` was used). `CHECKPOINT` is `satclip-resnet50-l10.ckpt` from `microsoft/SatCLIP-ResNet50-L10` on the Hugging Face Hub at commit `f41ed774863f2b0297e6f096eb3e3490888c03c2`, or `satclip-resnet50-l40.ckpt` from `microsoft/SatCLIP-ResNet50-L40` at `b66714c7308a55d12849d1ea43f892440d78e41a`, each with the SHA-256 the Hub lists.

`GLBD_DIR` is an unpacked copy of the GLBD-FED daily maxima (see `scripts/glbd.py`).

`station_covariates.py` and `tmax_offset_months.py` read the pinned sources at each station's cell (about 15 minutes each); the leave-one-out test takes about 15 minutes; the stage needs the Kenya run's daily copy; the others take a few minutes.

## References

Each DOI was checked on Crossref on 24 Nov 2026. What was read is stated; "read" for the station quality-control sources means read by a literature search made for this record.

- Dinku T, Faniriantsoa R, Cousin R, Khomyakov I, Vadillo A, Hansen JW, Grossi A (2022). ENACTS: Advancing climate services across Africa. *Frontiers in Climate* 3: 787683. <https://doi.org/10.3389/fclim.2021.787683> **Read in part**: the passages on temperature.
- Siebert A, Dinku T, Vuguziga F, Twahirwa A, Kagabo DM, del Corral J, Robertson AW (2019). Evaluation of ENACTS-Rwanda: A new multi-decade, high-resolution rainfall and temperature data set—Climatology. *International Journal of Climatology* 39(6): 3104-3120. <https://doi.org/10.1002/joc.6010> **Abstract only.**
- Hengl T, Heuvelink GBM, Rossiter DG (2007). About regression-kriging: From equations to case studies. *Computers & Geosciences* 33(10): 1301-1315. <https://doi.org/10.1016/j.cageo.2007.05.001> **Abstract only.**
- Hengl T, Heuvelink GBM, Perčec Tadić M, Pebesma EJ (2012). Spatio-temporal prediction of daily temperatures using time-series of MODIS LST images. *Theoretical and Applied Climatology* 107: 265-277. <https://doi.org/10.1007/s00704-011-0464-2> **Abstract and parts of the text.**
- Kilibarda M, Hengl T, Heuvelink GBM, Gräler B, Pebesma E, Perčec Tadić M, Bajat B (2014). Spatio-temporal interpolation of daily temperatures for global land areas at 1 km resolution. *Journal of Geophysical Research: Atmospheres* 119(5): 2294-2313. <https://doi.org/10.1002/2013JD020803> **Abstract only.**
- Roberts DR, Bahn V, Ciuti S, Boyce MS, Elith J, Guillera-Arroita G, Hauenstein S, Lahoz-Monfort JJ, Schröder B, Thuiller W, Warton DI, Wintle BA, Hartig F, Dormann CF (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40(8): 913-929. <https://doi.org/10.1111/ecog.02881> **Abstract only.**
- Ploton P, Mortier F, Réjou-Méchain M, Barbier N, Picard N, Rossi V, Dormann C, Cornu G, Viennois G, Bayol N, Lyapustin A, Gourlet-Fleury S, Pélissier R (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications* 11: 4540. <https://doi.org/10.1038/s41467-020-18321-y> **Abstract only.**
- Meyer H, Pebesma E (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. *Methods in Ecology and Evolution* 12(9): 1620-1633. <https://doi.org/10.1111/2041-210X.13650> **Abstract only.**
- Meyer H, Pebesma E (2022). Machine learning-based global maps of ecological variables and the challenge of assessing them. *Nature Communications* 13: 2208. <https://doi.org/10.1038/s41467-022-29838-9> **Abstract and parts of the text.**
- Wadoux AMJ-C, Heuvelink GBM, de Bruin S, Brus DJ (2021). Spatial cross-validation is not the right way to evaluate map accuracy. *Ecological Modelling* 457: 109692. <https://doi.org/10.1016/j.ecolmodel.2021.109692> **Abstract only.**
- Klemmer K, Rolf E, Robinson C, Mackey L, Rußwurm M (2025). SatCLIP: Global, general-purpose location embeddings with satellite imagery. *Proceedings of the AAAI Conference on Artificial Intelligence* 39(4): 4347-4355. <https://doi.org/10.1609/aaai.v39i4.32457> **Abstract and the passages on the air temperature task read, in a web search summary; not read in full.**
- World Meteorological Organization (2018). *Guide to Climatological Practices*. WMO-No. 100, 2018 edition. ISBN 978-92-63-10100-6. **Section 3.3 read.** Identified on WMO's own pages; read from a copy elsewhere because the WMO library could not be opened. A 2023 edition exists and was not read.
- World Meteorological Organization (2021). *Guidelines on Surface Station Data Quality Control and Quality Assurance for Climate Applications*. WMO-No. 1269. ISBN 978-92-63-11269-9. **Section 3 and annexes 1 and 2 read**, as for WMO-No. 100.
- Durre I, Menne MJ, Gleason BE, Houston TG, Vose RS (2010). Comprehensive automated quality assurance of daily surface observations. *Journal of Applied Meteorology and Climatology* 49(8): 1615-1633. <https://doi.org/10.1175/2010JAMC2375.1> **Read in full.**
- Dunn RJH, Willett KM, Thorne PW, Woolley EV, Durre I, Dai A, Parker DE, Vose RS (2012). HadISD: a quality-controlled global synoptic report database for selected variables at long-term stations from 1973–2011. *Climate of the Past* 8(5): 1649-1679. <https://doi.org/10.5194/cp-8-1649-2012> **Read in full.**
- Lussana C, Uboldi F, Salvati MR (2010). A spatial consistency test for surface observations from mesoscale meteorological networks. *Quarterly Journal of the Royal Meteorological Society* 136(649): 1075-1088. <https://doi.org/10.1002/qj.622> **Abstract only.**
- Båserud L, Lussana C, Nipen TN, Seierstad IA, Oram L, Aspelien T (2020). TITAN automatic spatial quality control of meteorological in-situ observations. *Advances in Science and Research* 17: 153-163. <https://doi.org/10.5194/asr-17-153-2020> **Read in full.**

Not read, and not relied on: Teutschbein C, Seibert J (2012), *Journal of Hydrology* 456-457: 12-29, <https://doi.org/10.1016/j.jhydrol.2012.05.052>, a review of bias-correction methods that includes the shift of the mean. The DOI was checked; the text could not be reached.

No published study was found that kriges the difference between CHIRTS (or ERA5) and stations in Africa, or that measures a coastal warm offset in CHIRTS.
