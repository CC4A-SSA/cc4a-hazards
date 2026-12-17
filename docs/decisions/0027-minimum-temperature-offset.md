# 0027 The minimum temperature gets its own offset, fitted on CLIMAT stations

**Status:** Accepted, 15 Dec 2026. Pete's words, typed in the CC4A orchestrator session: "Separate offset", in answer to whether the too-warm minimum should get a separate offset, a correction by distance from the sea, or a flag only. The way it is fitted, below, is **Pending expert review**. It supersedes the part of [decision 0015](0015-degree-days.md) that shifts the minimum by the maximum's offset, where a run sets `tmin_correction`.

## Context

The pipeline corrects the level of CHIRTS-ERA5 maximum temperature with an offset per cell, fitted on 634 stations ([decision 0010](0010-correcting-the-temperature-level.md)). Decision 0015 shifted the minimum by the same offset, because the product makes its minimum as the maximum less ERA5's daily range (Hersbach et al. 2020), and no station check of the minimum had been made.

That check was made on 15 Dec 2026 ([known flaws](../data/daily-sources.md#known-flaws)). Its data are the monthly means of the daily minimum that national services report in CLIMAT messages, as republished by Meteostat (CC BY 4.0), for 2015 to 2024. It uses the stations of the maximum's table that Meteostat lists under the same WMO or NOAA number and that report every calendar month in at least two years: 210 of 634.

- **The source's minimum is too warm almost everywhere.** It is 2.15 °C above the stations (median, source less station), while the maximum is about right at the same stations (median offset 0.0 °C).
- **So the daily range is too narrow,** by a median of 1.96 °C, and by more than 1 °C at 79 % of stations. It is too narrow in every region and most of all near the sea:

| Where | Stations | Minimum's offset, median °C | Maximum's offset, median °C | Range too narrow by, median °C |
|---|---|---|---|---|
| Within 10 km of the sea | 41 | +4.05 | +0.22 | 3.29 |
| 10 to 25 km | 11 | +3.22 | −0.02 | 2.69 |
| 25 to 50 km | 2 | +1.58 | −1.21 | 2.80 |
| 50 to 100 km | 5 | +0.89 | −0.15 | 1.26 |
| 100 km or more | 151 | +1.59 | −0.02 | 1.64 |
| West / Central / East / Southern | 87 / 25 / 75 / 23 | +1.53 / +1.34 / +2.89 / +2.17 | −0.24 / −0.19 / +0.90 / +0.46 | 1.81 / 1.96 / 2.17 / 1.81 |

After decision 0015's shift the minimum therefore stays about 2 °C too warm, and degree days made from the minimum and maximum (the sine method of decision 0015) are too high.

## Decision

1. **The minimum gets an offset of its own, estimated as the maximum's is:** regression-kriging (Hengl et al. 2007) on the same thirteen values describing a cell, fitted on the minimum's own station offsets. Corrected minimum = source minimum − the cell's minimum offset. Day-to-day variation and trend are left as they are.
2. **Its station table** is `station_tmin_offsets_2015_2024.csv`: the maximum's table, restricted to the 210 stations above, with `bias` set to the minimum's offset. It is made by `scripts/tmin_at_climat_stations.py` and `scripts/tmin_station_table.py` without new downloads beyond Meteostat's station files, and pinned by its SHA-256 in the run settings as `tmin_correction`.
3. **The shortest kriging range allowed is 150 km**, about the median distance between neighbouring stations of the table (146 km; quartiles 99 and 216). Left free, the fit chooses a range of 17 km with no noise term. That range is shorter than almost any distance between two stations, so it cannot be estimated from them, and it would copy each station's own value, siting included, into the cells around it. With the bound the fit settles well inside it: a range of 527 km, a spatial standard deviation of 0.20 °C, and a noise term of 0.99 °C that no map reproduces (the maximum's is 0.82 °C). The maximum's model is unchanged.
4. **A stage of its own, `tmin-offset`**, beside `tmax-offset`, writes `tmin_offset.zarr` (`offset`, `se`, `se_station`). It reads the daily minimum from the run's own copy (`acquire-tmin`), which matches the provider's files to the tenth ([daily sources](../data/daily-sources.md#what-acquire-checks)), so it needs no further read of the source. Relief tiles read from NOAA are kept on disk, so a rerun reads nothing over the network.
5. **`dekads` subtracts the minimum's own offset from the minimum** where the run sets `tmin_correction`; otherwise the maximum's, as before. The sensitivity setting `tmax_offset_shift_se` moves each offset by its own standard errors.

## Results

Typical error (root mean square) of the estimated minimum offset at stations left out, °C (`scripts/model_tmax_offsets.py` on the minimum's table):

| Method | Squares: all 210 | Squares: East 75 | Squares: Kenya 10 | Squares: Namibia 6 | Countries: all |
|---|---|---|---|---|---|
| No correction | 2.84 | 3.57 | 4.37 | 1.79 | 2.84 |
| Distance-weighted mean within 300 km | 2.17 | 2.84 | 4.09 | 1.78 | 2.76 |
| Regression only | 1.09 | 1.22 | 1.29 | 1.49 | 1.11 |
| **Regression-kriging** | **1.09** | 1.23 | 1.29 | 1.49 | **1.11** |
| Gradient-boosted trees | 1.17 | 1.45 | 2.14 | 1.51 | 1.19 |

The same, coast and inland (squares; regression-kriging):

| Stations | Number | No correction | Corrected | Mean error | Within 1 °C |
|---|---|---|---|---|---|
| Within 25 km of the sea | 52 | 4.28 | 1.16 | −0.08 | 58 % |
| 25 to 100 km | 7 | 1.69 | 0.89 | +0.22 | 86 % |
| 100 km or more | 151 | 2.19 | 1.07 | −0.01 | 68 % |

- **The correction takes the typical error of the minimum from 2.8 °C to 1.1 °C** over Africa as a whole, and from 4.3 to 1.2 °C at the coast, with no bias left by distance from the sea.
- **Almost all of it is the regression,** which explains 64 % of the variance between stations (the maximum's explains 37 %). The largest weights are on the cell's mean minimum, its height and its mean daily range: where the source's range is narrow, its minimum is too warm. Kriging adds nothing measurable, as the bound above leads one to expect; it is kept so that the two offsets are made the same way and both carry a standard error.
- **Its standard errors are honest:** 92 % of held-out stations fall within 1.96 standard errors in the square folds (95 % expected).
- Mapping the error of the range instead (the minimum's offset less the maximum's), and adding it to the maximum's map, does worse: 1.30 °C for the range alone in the square folds, before the maximum's own error is added.

## Why

- **Pete chose it** over a correction by distance from the sea and over a flag.
- **The error is not only coastal.** Inland the range is still 1.6 °C too narrow, so a correction by distance from the sea alone would leave most of Africa about 1.6 °C too warm at night.
- **The same method as the maximum** keeps one piece of code, one way of judging it, and a standard error for every cell.

## Consequences

- **A station's minimum says more about its own site than its maximum does.** Minima depend on cold air draining and pooling at night, so a station on a valley floor reads colder than the cell around it (Lundquist and Cayan 2007), and a station in a town reads warmer, because towns warm the minimum more than the maximum (Karl et al. 1988). The noise term (0.99 °C) holds this. The bound of decision point 3 keeps it out of the map. Where the stations of a region share a siting bias (airports, valley towns), the map carries it.
- **Fewer stations than the maximum** (210 against 634), and fewer still in some places: 10 in Kenya, 6 in Namibia. Cells far from them fall back to the regression.
- **Degree days fall and cycles lengthen** wherever the minimum drops. The base-8 maize classes of [decision 0023](0023-maize-classes-base-8.md) and the heat sums of the `seasons` stage are rebuilt with it (*Rebuild*, below).
- **The coastal flag of [decision 0025](0025-minimum-near-water-flag.md) stays.** It marks cells where the source's range has collapsed; the correction moves the minimum's level there but cannot restore the day-to-day range.
- **Not independent.** As for the maximum, stations behind the product's climatology may be among those that check it.

## Rebuild

Run on 15 Dec 2026 (`tmin-offset`, then `dekads` version 4, `calendar` and `seasons`; Kenya calendar `52a4941d09979dce`, seasons `c7c316377cf87f37`; Sahel calendar `235bf318dce728ad`, seasons `6fda4e9b9b4b120d`). Before is the shared offset of decision 0015. Degree days are yearly means over 1991 to 2020; season figures are per cell-year, cells counted alike, not by crop area.

| | Kenya | Sahel |
|---|---|---|
| Minimum's offset, median (5th to 95th percentile), °C | 2.66 (1.21 to 4.38) | 1.46 (0.62 to 2.52) |
| Mean minimum, change, median (5th to 95th), °C | −0.60 (−2.40 to +0.20) | −1.30 (−1.90 to −0.70) |
| Degree days above 8 °C, change, median | −2.1 % | −3.0 % |
| Degree days above 30 °C, change, median (5th percentile) | −2.8 % (−12.1 %) | −5.8 % (−9.5 %) |
| Maize cycle, first season, median days | 99 to 101 (largest change +36) | 96 to 99 (largest +15) |
| Maize, longest class, first season | 47.9 % to 43.3 % of cells | 98.0 % to 97.5 % |
| Groundnut heat, first season: above 170 / 300 / 600 | 2.7 / 0.1 / 0 % to 2.2 / 0.0 / 0 % | 38.0 / 14.7 % / 115 cell-years to 35.7 / 11.4 % / 16 cell-years |
| Groundnut heat, second season: above 170 / 300 | 29.5 / 1.1 % to 27.2 / 0.6 % | (one season) |

- **The change is smaller in Kenya** than the station check suggests, because Kenya's minimum was already shifted by its maximum's offset (median 2.02 °C over the box); its own offset is 0.64 °C larger at the median, and smaller in 9 % of cells, where the minimum rises a little.
- **In the Sahel the maximum's offset was near 0** (median 0.06 °C; the minimum's is larger in every cell), so the minimum now falls by about 1.3 °C, degree days above 30 °C by about 6 %, and the share of groundnut seasons above the two-slope break (300) from 14.7 to 11.4 %.
- **Maize cycles lengthen by a few days**: degree days above 8 °C fall by 2 to 3 %.

## Rerun

```bash
cd scripts && uv run python tmin_at_climat_stations.py ../data/inputs/station_offsets_2015_2024.csv 2015 2024 CHECK.csv
uv run python scripts/tmin_station_table.py CHECK.csv data/inputs/station_offsets_2015_2024.csv data/inputs/station_tmin_offsets_2015_2024.csv
uv run python scripts/model_tmax_offsets.py data/inputs/station_tmin_offsets_2015_2024.csv
uv run cc4a-hazards tmin-offset runs/kenya.yaml
```

## References

All checked on Crossref, 15 Dec 2026.

- Hengl, T., Heuvelink, G. B. M. and Rossiter, D. G. (2007). About regression-kriging: from equations to case studies. *Computers & Geosciences* 33, 1301–1315. doi:10.1016/j.cageo.2007.05.001
- Roberts, D. R. and others (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40, 913–929. doi:10.1111/ecog.02881
- Hersbach, H. and others (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society* 146, 1999–2049. doi:10.1002/qj.3803
- Verdin, A. and others (2020). Development and validation of the CHIRTS-daily quasi-global high-resolution daily temperature data set. *Scientific Data* 7, 303. doi:10.1038/s41597-020-00643-7
- Lundquist, J. D. and Cayan, D. R. (2007). Surface temperature patterns in complex terrain: daily variations and long-term change in the central Sierra Nevada, California. *Journal of Geophysical Research: Atmospheres* 112, D11124. doi:10.1029/2006JD007561
- Karl, T. R., Diaz, H. F. and Kukla, G. (1988). Urbanization: its detection and effect in the United States climate record. *Journal of Climate* 1, 1099–1123. doi:10.1175/1520-0442(1988)001<1099:UIDAEI>2.0.CO;2
- Meteostat monthly station data (CLIMAT means), CC BY 4.0: <https://meteostat.net>
