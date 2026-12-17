# Daily sources

The pipeline reads two daily variables. Both come as Zarr version 3 cubes on the Hugging Face Hub, made by the CGIAR Climate Data Hub from the Climate Hazards Center's files. A run pins each to one commit.

| | Rainfall | Maximum temperature |
|---|---|---|
| Product | CHIRPS v3.0 daily, "rnl" version | CHIRTS-ERA5 daily |
| Variable in the store | `precip` | `Tmax` |
| Stored as | whole tenths of a millimetre, 16-bit | whole tenths of a degree Celsius, 16-bit |
| No-data value | −9999 | −32768 |
| Grid | 0.05°, 60° S to 60° N | 0.05°, 60° S to 70° N |
| Days | 1 Jan 1981 to 31 Oct 2026 | 1 Jan 1981 to 9 Nov 2026 |
| Complete years | 1981 to 2025 | 1981 to 2025 |
| Chunks | 128 days by 300 by 300 cells | the same |
| Pinned commit in the run files | `17f9c1fb` (14 Nov 2026) | `828b1959` (14 Nov 2026) |

Read from the stores' own metadata on 23 Nov 2026.

## What they are

**CHIRPS v3.0** blends satellite estimates of rainfall with station data (Funk et al. 2015, for the method). It is a five-day product. The daily values are each five-day total split into days using ERA5 rainfall. So totals over five days or more are CHIRPS, and which days were wet within those five days is ERA5's.

**CHIRTS-ERA5** is not the station-blended CHIRTS-daily of Verdin et al. (2020), which stops in 2016. It lays the day-to-day variation of ERA5 over the monthly CHIRTS record. Its providers publish it in their "experimental" tree. The store's own metadata advises against using it for heat thresholds without screening, and without review.

References are in [decision 0009](../decisions/0009-daily-copy-and-dekadal-cube.md#references).

## What `acquire` checks

Every check, and what stops the run, is listed in [decision 0009](../decisions/0009-daily-copy-and-dekadal-cube.md#checks-that-stop-the-run). The result of the checks is kept in the `details` of the output's [provenance record](../reference/outputs.md).

For `runs/kenya.yaml` (Kenya box, 1981 to 2025), built on 23 Nov 2026:

| | Rainfall | Maximum temperature |
|---|---|---|
| Days copied | 16,436 | 16,436 |
| Cells with data, of 35,700 | 33,428 | 33,241 |
| Smallest and largest value | 0 and 577.9 mm | 0.8 and 48.2 °C |
| Mean over the box, lowest and highest year | 1.43 and 3.21 mm a day | 31.2 and 32.6 °C |
| Mean over the box, 1981 and 2025 | 2.49 and 1.92 mm a day | 31.4 and 32.4 °C |
| Cells repaired | none | none |
| Days with no data, or with a changed mask | none | none |
| Time to copy | 145 s | 122 s |

Every check passed. The box takes in parts of Ethiopia, Somalia, Tanzania and Uganda, and much of it is hot lowland, which is why its mean maximum is above 31 °C.

**The copy against the provider's own files** (15 Dec 2026). The pipeline reads CHIRTS-ERA5 from a copy on the Hugging Face Hub. Eight of the provider's daily global GeoTIFFs (maximum and minimum, on 15 January, April, July and October 2019, 214 MB in all, from <https://data.chc.ucsb.edu/experimental/CHIRTS-ERA5/>) were compared cell by cell with the same days in the Kenya and Sahel copies: 1,479,680 cell-days. The grids line up exactly; no cell has data in one and not the other; and every cell agrees to within 0.05 °C, the rounding of the copy's tenths of a degree. So the Hub copy holds the provider's values. Rerun: `uv run python scripts/chirts_hub_vs_provider.py TIF_DIR DAILY.zarr TMIN.zarr [DAILY.zarr TMIN.zarr ...]`.

## How the temperature product is made

Read on 23 Nov 2026: the provider's notes and web page for CHIRTS-ERA5, the paper on the daily product it extends (Verdin et al. 2020, in full), and the paper on the monthly product underneath both (Funk et al. 2019: abstract, overview, data, the climatology method, the opening of the validation, and the conclusions). What was not read is listed under [References](#references).

**The long-term level and the day-to-day weather come from different places.**

1. *The level is a climatology.* For each cell and calendar month, CHIRTS-ERA5 takes the 1983 to 2016 mean of monthly CHIRTS maximum temperature. That mean is, in turn, the CHIRTS climatology (the papers call it CHTclim) plus anomalies that average to about zero.
2. *The weather is ERA5.* Each day's ERA5 maximum is turned into a departure from ERA5's own 1983 to 2016 mean for that month, rescaled by the ratio of the two products' monthly spread, and added to the level. So the day-to-day and year-to-year variation, and the trend, are ERA5's.
3. *The satellite and station anomalies of CHIRTS are not in CHIRTS-ERA5.* They shaped the monthly CHIRTS record for 1983 to 2016, and only its mean is carried over. This is a difference from CHIRTS-daily, which adds ERA5's within-month variation to each month's own CHIRTS value.

**How the climatology was built** (Funk et al. 2019):

- From about 12,300 station normals of maximum temperature in an FAO database. The paper says the period of these normals "is poorly specified", mostly 1950 to 1980.
- A local regression at each place relates the station normals to a reanalysis mean (MERRA-2 in Funk et al. 2019; Verdin et al. 2020 says ERA5), elevation, latitude and longitude. Where stations are dense the regression uses those within about 50 km. Where they are sparse, within about 300 km.
- What the regression misses at each station is spread to nearby cells, fading to nothing with distance from the station.
- The result is moved from the period of the normals to 1981 to 2010 by adding the change between the two periods in a coarse gridded dataset (CRU TS 4.01).
- Elevation enters through a square root, because without it "very high elevations ended up being unrealistically cold", and because "weather stations are almost always located in valleys".

**What the satellite contributes.** Cloud-screened infrared brightness temperature, used as a standardised anomaly only. The authors note that their screening favours warm observations and say this does not reach the product, because only anomalies are used. The satellite does not set the level.

**What was done about faults in the station data** (Funk et al. 2019, sections 3, 4b and 4d):

| Station input | Sets | Treatment described |
|---|---|---|
| About 12,300 FAO station normals | **The level**, through the climatology, and so the level of CHIRTS-ERA5 | None for individual stations. The authors note the normals' period is poorly specified, mostly 1950 to 1980, which makes them read too cool for 1981 to 2010. They correct this with one field: the change between 1950–80 and 1981–2010 in CRU TS 4.01, a 0.5° gridded dataset. Elevation enters through a square root because stations sit mostly in valleys |
| Berkeley Earth station archive, with GTS reports from 2002 | Month-to-month variation of CHIRTS (not carried into CHIRTS-ERA5, except through the 1983 to 2016 mean) | Berkeley Earth's own homogenisation (breakpoints found by comparison with neighbours). Then five screening tests, one of them against the climatology; about 10 to 12 % of stations removed. Each station is turned into departures from its own 2003 to 2016 median, so a constant fault in a station cancels |
| Satellite infrared | Month-to-month variation | Shifts between satellites aligned to CRU. A warm bias from cloud screening is removed by working in standardised departures |

What follows for this pipeline (my reading, not the authors'):

- **Nothing corrects a fault in the level of an individual FAO normal.** Where a normal is wrong, or the station has moved, or its surroundings have changed since 1950 to 1980, the error goes into the climatology, and from there into CHIRTS-ERA5.
- **The warming between the two periods comes from a coarse gridded dataset** that rests on few African stations. Where that change is too large, the level is too warm.
- **The fault in NOAA's daily maxima in southern Africa** (below) does not reach the level of the product: the daily archives enter only as departures from each station's own median.
- **The residuals of the regression are spread from each FAO station and fade with distance**, so near a station the climatology should match that station's normal. An offset of 3 °C at a Kenyan station then points to a difference between the station's normal of 1950 to 1980, shifted by CRU's warming, and its climate today, or to a station that was not among the normals. Which of these it is was not tested. Comparing the monthly CHIRTS product, or its climatology if that is published on its own (not checked), with the same stations would show whether the offset is already there or is added in a later step.

## What the providers tested, and what they did not

| Tested | Result | Where |
|---|---|---|
| Monthly anomalies, with stations withheld | Correlation 0.8 to 0.9, mean absolute error 0.8 to 1.0 °C | Funk et al. 2019 |
| Daily anomalies in the three hottest months, against two station archives | Africa: correlation 0.81, mean absolute error 1.1 °C | Verdin et al. 2020 |
| Mean level, all months, same stations | Africa: +0.11 °C. Globe: +0.12 °C. Australia: +0.39 °C | Verdin et al. 2020 |
| Global land mean against CRU | CHIRTS 17.8 °C, CRU 17.1 °C, MERRA-2 16.4 °C. The spatial pattern correlates at 0.99 | Funk et al. 2019 |

What limits these tests for our purpose:

- **Almost all of the testing is of anomalies**, with each station's monthly mean removed first. That says how well the product follows the weather. It says nothing about whether the level is right. Verdin et al. state this themselves.
- **The one test of the level removed the stations that disagree most.** Before the comparison, a station was dropped if its median differed from the CHIRTS climatology by more than 5 °C, or by more than three standard deviations. A place where the climatology is far off is therefore not in the reported bias. By our figures below, two of our fifteen stations are that far off on average (Marsabit and Malindi), and a third in some months (Mandera).
- **The reported bias is one number per continent.** +0.11 °C for Africa is an average over every station that passed. It does not say what happens in East Africa.
- **The test stations are not independent.** Verdin et al. note that the two station archives probably fed the station data used to build the product.
- **The Horn of Africa is named as a weak area**: "a relatively large swath across central Africa, the Horn of Africa, and a small bubble in northern Mali", where the expected skill for anomalies is lowest.
- **CHIRTS-ERA5 itself has no validation paper.** Its page describes how it is made. The provider files it under "experimental".

## What an independent study found

Parsons et al. (2022) compared CHIRTS-daily with 30 years or more of daily records at eight stations in Niger, Ghana, Kenya, Tanzania and Zambia. The records came from the national meteorological services, and from ICRISAT for Niger. The text was read in full; the tables could not be read.

- For maximum temperature the bias was between −0.5 and +0.5 °C at seven stations.
- **The eighth is Kisumu, in Kenya**, where the product was too warm in every month. Across all stations and months the bias ran from −1.7 to +2 °C. The authors call Kisumu the poorest of the eight on every measure and point to the lake, the equator and the nearby highlands.
- Minimum temperature was too warm everywhere, by 6.4 °C at Kisumu. In the product the minimum is the maximum less ERA5's daily range, so an offset in the maximum passes straight to the minimum.

So the one Kenyan station in an independent study, using the met service's own records, shows the same thing as the comparison below. Seven stations elsewhere in Africa do not.

## Against weather stations

```bash
uv run python scripts/compare_tmax_with_stations.py runs/kenya.yaml 2015 2024
```

The script takes the daily maxima of 15 Kenyan stations from NOAA's Global Surface Summary of the Day (GSOD) and compares each with the cell it lies in, over the days both have. The stations were chosen by hand to cover the country, from the coast to the highlands and the dry north and east. They are not every Kenyan station in the archive.

**Only summaries over the 15 stations are given here.** GSOD's readme still restricts passing on non-US station data and products derived from them (see the [licence register](licences.md)), so no station's values or series are published. The script prints them per station for whoever runs it.

| Summary over 15 stations, 2015 to 2024 | Value |
|---|---|
| Days compared per station | about 800 to 3,600 |
| Mean offset, cube minus station | +2.8 °C |
| Median offset | +2.7 °C |
| Stations where the cube is warmer | 14 of 15 |
| Range of the station offsets | −0.3 to +6.4 °C |
| Correlation of the daily series | 0.72 to 0.90 |

**The cube is warmer than the stations, by 2.8 °C on average.** The offset is not the same everywhere: it is within about 1 °C at the dry north-west and the western highland stations, 2 to 4 °C at most others, and 4 to 6 °C on the coast and at one mountain station above a hot plain.

**The offset is nearly the same in every month.** Add `--monthly` to the command. Averaged over the 15 stations, the offset runs from +2.4 °C (June) to +3.3 °C (November). At the median station it changes by 1.4 °C across the year, and by at most 3.3 °C.

An offset that does not change with the season is in the level, which is the climatology. It is not in the weather, which is ERA5's. The day-to-day agreement is good (correlations of 0.7 to 0.9).

**The offset is not new, and it has grown a little.** The same comparison, decade by decade (give the script a first and a last year):

| Years | Mean offset, 15 stations |
|---|---|
| 1985 to 1994 | +2.3 |
| 1995 to 2004 | +2.4 |
| 2005 to 2014 | +2.5 |
| 2015 to 2024 | +2.8 |

The rise of about half a degree over forty years means the cube warms faster than the stations. Whether that is ERA5 or the stations is not known from this. For Kisumu, the warmest station of Parsons et al., our 1985 to 2014 offset is at the upper end of the range they report across their stations.

**Other explanations that were checked.**

- *The stations read low.* On days with a reported maximum the gap is smaller by about 0.6 °C on average, so maxima taken from hourly reports do read a little low. That is a small part of the gap. And the NOAA maxima are not far off in Kenya: at the 18 Kenyan stations that also have official monthly means or cleaned daily maxima, they read 0.2 °C lower at the median (see [across sub-Saharan Africa](#across-sub-saharan-africa)).
- *The cube is in the wrong place.* It is not. The coldest cell in the box is half a cell from the summit of Mount Kenya, and the coldest cell further south is half a cell from Kibo on Kilimanjaro.
- *A cell is not a point.* True, and it explains Marsabit, which stands on a mountain above a hot plain. It does not explain the coast: the cube is 34 to 35 °C across the whole coastal strip at the latitudes of Mombasa and Malindi, several degrees above the coastal stations.

```bash
uv run python scripts/kenya_tmax_landmarks.py runs/kenya.yaml
```

```text
kenya: mean daily maximum, last 10 years of the run
coldest cell near Mount Kenya: 11.3 degC at -0.125, 37.325, 0.5 cell(s) from the summit at -0.15, 37.31
coldest cell near Kilimanjaro: 11.9 degC at -3.075, 37.375, 0.5 cell(s) from the summit at -3.07, 37.35
Mombasa latitude, -4.05, from 39.2 E to 39.8 E: 34.2 34.4 34.3 34.5 34.5 34.4 34.6 34.7 34.6 34.4 34.2 sea
Malindi latitude, -3.23, from 39.6 E to 40.3 E: 34.8 34.3 34.3 34.5 34.8 34.9 35.0 35.1 35.1 35.1 35.2 sea sea sea
middle of Lake Victoria (-1.025, 33.575): 30.1 degC
```

**Two more signs that the level is off in places.** The mean maximum in the cube is about 11 °C on the summit of Mount Kenya and 12 °C on Kibo. Both are above 5,000 m and carry glaciers. And the cube gives about 30 °C over the middle of Lake Victoria, which its own description says should be no data.

## Across sub-Saharan Africa

The Kenya comparison used one kind of station data. This one uses three, because the first turned out to be wrong in places.

| Kind of station data | What it is | Stations used | Weakness |
|---|---|---|---|
| **Official monthly means** | The monthly mean of the daily maximum that meteorological services report to the World Meteorological Organization (CLIMAT messages), as republished by Meteostat | 211 | Monthly only. Fewer stations |
| **Cleaned daily maxima** | GLBD-FED (Yang et al. 2026): daily maxima rebuilt from each station's sub-daily reports for one fixed 24-hour window, with mis-recorded values corrected | 496 | Built from the same reports as the next kind |
| **NOAA daily maxima** | Global Surface Summary of the Day, as in the Kenya comparison | 554 | Reads too warm where a day's reports straddle midnight UTC, "primarily" in southern Africa among other regions (Yang et al. 2026) |

```bash
uv run python scripts/tmax_offsets_at_climat_stations.py runs/kenya.yaml 2015 2024 monthly.csv
uv run python scripts/tmax_offsets_at_stations.py runs/kenya.yaml 2015 2024 cleaned.csv GLBD_DIR
uv run python scripts/tmax_offsets_at_stations.py runs/kenya.yaml 2015 2024 noaa.csv
uv run --with xarray --with netCDF4 python scripts/station_cell_heights.py monthly.csv monthly.csv
uv run python scripts/combine_tmax_offsets.py monthly.csv cleaned.csv noaa.csv combined.csv
uv run --with matplotlib python scripts/plot_tmax_offsets.py combined.csv combined.png
```

Each of the first three takes every station of sub-Saharan Africa its source has, and compares it with the cell of the temperature source it lies in, over 2015 to 2024. They read the source straight from the pinned store. The fourth adds the height of each station's cell (run it on all three tables). The fifth puts the three together and prints every figure below. `GLBD_DIR` is an unpacked copy of the GLBD-FED archive; `scripts/glbd.py` says where to get it.

A station is used if it has at least 730 days (or 24 months) in common with the source, and its departures from its own monthly means follow the source's with a correlation of 0.5 or more. No station is dropped for disagreeing with the source about the level.

### Do the three kinds agree with each other?

The bias from one kind less the bias from another, at stations that have both. Zero means the two kinds of station data give the same answer.

| Region | Cleaned daily less official monthly | NOAA daily less official monthly | NOAA daily less cleaned daily |
|---|---|---|---|
| West | +0.04 (75 stations) | +0.10 (76) | +0.06 (119) |
| Central | +0.12 (18) | +0.32 (23) | +0.06 (23) |
| East | +0.09 (44) | +0.12 (50) | +0.03 (104) |
| Southern | +0.01 (15) | −0.91 (15) | −1.15 (210) |

- **Official monthly means and cleaned daily maxima agree to within about 0.1 °C everywhere.** They are made in different ways, by different bodies, so this is the strongest evidence that both are right.
- **NOAA daily maxima read about 1 °C too warm in southern Africa.** In South Africa the gap is 1.2 °C over 172 stations. This is the fault that Yang et al. (2026) describe.
- Outside southern Africa the NOAA daily maxima are sound, to within about 0.1 °C.

So each station is counted once, from the most trusted kind that has it: official monthly means, then cleaned daily maxima, then NOAA daily maxima. Stations with NOAA data only are left out in the six countries where NOAA disagrees with the better kinds by more than 0.5 °C (Congo, Eswatini, Madagascar, Namibia, South Africa, Zambia). That leaves out 7 stations.

### The result

634 stations: 211 from official monthly means, 344 from cleaned daily maxima, 79 from NOAA daily maxima. Bias is source minus station, °C.

| Region | Stations | Median bias | 95 % interval | Within 1 °C | Source warmer by more than 2 | Source cooler by more than 2 |
|---|---|---|---|---|---|---|
| West | 150 | −0.1 | −0.3 to +0.1 | 85 % | 2 % | 0 % |
| Central | 63 | +0.1 | −0.2 to +0.5 | 56 % | 3 % | 2 % |
| East | 195 | +0.9 | +0.8 to +1.1 | 48 % | 18 % | 1 % |
| Southern | 226 | 0.0 | −0.2 to +0.3 | 59 % | 4 % | 7 % |

The interval comes from resampling one-degree squares 2,000 times, so a cluster of stations in one place counts once.

Countries with at least ten stations, from the warmest offset to the coolest:

| Country | Stations | Median bias | 95 % interval |
|---|---|---|---|
| Kenya | 24 | +2.9 | +2.1 to +3.8 |
| Chad | 11 | +1.2 | +1.0 to +1.5 |
| Sudan | 26 | +1.2 | +0.9 to +1.5 |
| Mozambique | 26 | +1.0 | +0.8 to +1.3 |
| Uganda | 11 | +0.9 | +0.3 to +1.2 |
| Botswana | 17 | +0.8 | +0.5 to +1.2 |
| Ethiopia | 15 | +0.7 | −0.1 to +2.4 |
| Angola | 12 | +0.5 | 0.0 to +1.2 |
| Zimbabwe | 22 | +0.5 | +0.2 to +1.1 |
| Zambia | 25 | +0.4 | +0.2 to +0.8 |
| Mauritania | 10 | +0.3 | −0.2 to +0.7 |
| Tanzania | 15 | +0.3 | +0.1 to +1.4 |
| Madagascar | 17 | +0.1 | −0.2 to +1.1 |
| Niger | 20 | +0.1 | −0.4 to +0.4 |
| Nigeria | 16 | 0.0 | −0.2 to +0.5 |
| South Africa | 179 | 0.0 | −0.2 to +0.3 |
| Mali | 14 | −0.1 | −0.4 to +0.1 |
| Ghana | 22 | −0.1 | −0.7 to +0.4 |
| Cote d'Ivoire | 13 | −0.2 | −0.6 to +0.2 |
| Senegal | 12 | −0.3 | −0.6 to +0.2 |
| Togo | 10 | −0.4 | −0.9 to 0.0 |
| Congo | 15 | −1.1 | −1.5 to −0.4 |
| Namibia | 20 | −2.1 | −2.5 to −1.4 |

What it shows:

1. **Over most of sub-Saharan Africa the level of the source is right.** In West, Central and Southern Africa the median offset is within 0.1 °C of zero, and the interval includes zero.
2. **East Africa is about 1 °C too warm, and Kenya about 3 °C.** Kenya is the worst country by a wide margin, on all three kinds of station data (+2.8, +2.3 and +2.9 °C). Of the eight largest warm offsets in the cleaned daily data, five are Kenyan.
3. **Namibia is about 2 °C too cool**, also on all three kinds. The coolest cells are on the Atlantic coast, where a cold sea meets a hot interior within a few kilometres.
4. **A belt of moderate warm offset, about 1 °C, runs through Chad, Sudan, Uganda and Mozambique.**
5. **Hot days follow the level.** Days above 35 °C in the cleaned daily data, source against station: 0.96 times as many in the west, 1.0 in the centre, 1.35 in the east, 0.75 in the south, and 2.1 times in Kenya.

### Does it survive the usual objections?

The regional medians again, under other choices. Number of stations in brackets.

| Choice | West | Central | East | Southern |
|---|---|---|---|---|
| As above | −0.07 (150) | +0.06 (63) | +0.92 (195) | +0.04 (226) |
| Only stations within 100 m of their cell's height | −0.05 (145) | +0.11 (59) | +0.92 (180) | 0.00 (206) |
| Only stations with no sea nearby | −0.15 (121) | −0.02 (53) | +0.93 (163) | +0.04 (190) |
| Adjusted for height at 4.5 °C per km | −0.14 | +0.07 | +1.00 | +0.06 |
| Adjusted for height at 6.5 °C per km | −0.15 | 0.00 | +1.02 | +0.11 |
| Adjusted for height at 8.8 °C per km | −0.17 | 0.00 | +0.99 | +0.08 |
| Without the rule that a station must follow the source | −0.04 (153) | +0.05 (66) | +0.91 (198) | +0.02 (227) |

Nothing moves by more than 0.1 °C. Height is not the explanation: 94 % of stations stand within 100 m of the mean height of their cell.

### A fourth check: WMO station normals, 1991 to 2020

```bash
uv run python scripts/tmax_offsets_at_wmo_normals.py runs/kenya.yaml normals.csv combined.csv
```

The WMO Climatological Standard Normals are the 30-year monthly means that each meteorological service worked out for its own stations. For maximum temperature the value is the mean of the daily maximum in each calendar month. This is the most direct test of the level there is, because the level of the temperature source is itself a monthly climatology. It also covers other years (1991 to 2020), and it rests on the services' full records, not on what reached the international archives.

Twenty-three countries of sub-Saharan Africa sent normals of maximum temperature, for 314 stations. **Kenya, Namibia, Ethiopia, Mozambique, Chad and Uganda sent none**, so this check says nothing about the countries with the largest offsets.

| Region | Stations | Median bias | Middle half of stations | Within 1 °C |
|---|---|---|---|---|
| West | 155 | −0.2 | −0.6 to +0.2 | 80 % |
| Central | 9 | −0.4 | −0.6 to −0.1 | 89 % |
| East | 109 | +0.5 | 0.0 to +1.1 | 65 % |
| Southern (South Africa only) | 13 | +0.5 | +0.1 to +0.8 | 77 % |

- **It agrees with the three-source result.** At the 78 stations in both, the bias from the normals is 0.1 °C lower at the median. The east is a little less warm here (+0.5 against +0.9 °C) because the east of this check is Sudan, Zambia, Madagascar, Rwanda and Tanzania, without Kenya.
- **Sudan (+0.8 °C, 28 stations), Rwanda (+0.9 °C, 12) and Zambia (+0.4 °C, 30) are warm here too.** Nigeria is +0.0 °C over 45 stations.
- Within a station the monthly offset runs over a range of 1.4 °C at the median, so the offset is not quite constant through the year.
- **Niger's submission is set aside.** Its normals are about 4 °C above what the same stations report month by month (Niamey: 40.2 °C against 36.7 °C), and 34 °C for January at Agadez. They look like the mean of each month's highest value, not the mean of the daily maximum. Left in, they would show the source 4 °C too cool across Niger, which the other three kinds of data rule out.

### Level or warming?

```bash
uv run python scripts/tmax_offset_components.py runs/kenya.yaml combined.csv GLBD_DIR components.csv
```

An offset today can come from a level that was already wrong, or from the source warming faster or slower than the station. CHIRTS-ERA5 takes its level from monthly CHIRTS and its trend from ERA5, so the two point to different causes. The script splits each station's offset of 2015 to 2024 into two parts that add up exactly: the **baseline offset** (source less station, 1981 to 2010) and the **warming difference** (the source's warming to 2015 to 2024, less the station's). It reads only CHIRTS-ERA5, and takes both periods of a station from the cleaned daily maxima (GLBD-FED), so that they are measured the same way.

Only 100 stations have all twelve months in both periods: the cleaned archive is thin in Africa before 2010. Median over stations, °C:

| Region | Stations | Station warming | Source warming | Offset 2015–2024 | Baseline offset | Warming difference |
|---|---|---|---|---|---|---|
| West | 53 | +0.46 | +0.66 | −0.20 | −0.17 | +0.13 |
| Southern | 41 | +1.22 | +0.82 | +0.19 | +0.40 | −0.25 |
| East | 6 | +0.03 | +0.51 | +1.32 | +0.88 | +0.56 |
| All | 100 | +0.55 | +0.68 | −0.12 | −0.04 | +0.03 |

- **Where there are enough stations, the offset is mostly level, and the trends nearly agree.** In West Africa the source warms 0.1 °C more than the stations over about 25 years; in southern Africa 0.25 °C less.
- **The east cannot be read from this table.** At Kenyan stations the cleaned archive changes how it makes the daily maximum: in 1981 to 2010 it comes from a reported maximum on 92 to 97 % of days, in 2015 to 2024 on only 20 to 52 %, the rest taken from hourly temperatures, which read low. So the stations' warming is understated, and the warming difference overstated. In the west and south the share of reported maxima barely changes (97 to 94 %, and 100 to 99 %).
- **For three Kenyan stations the recent offset can be taken from the official monthly means instead**, which are not affected:

| Station | Baseline offset, 1981–2010 | Offset 2015–2024, official monthly means | Change |
|---|---|---|---|
| Mombasa | +3.7 | +3.6 | −0.1 |
| Nairobi JKIA | +1.5 | +1.9 | +0.4 |
| Lodwar | −0.9 | −0.8 | +0.1 |

At these three the offset was already there in 1981 to 2010, and has changed by at most 0.4 °C since. **So in Kenya too, the offset looks like a wrong level, which CHIRTS-ERA5 takes from monthly CHIRTS, more than a wrong trend from ERA5.** Three stations is not enough to be sure, and the stations with the largest offsets today (Meru, Embu, Malindi, Nyeri, Marsabit) do not have the older data.

- The same change in how maxima are made explains a smaller gap seen earlier: in Kenya the cleaned daily maxima give a recent offset of +2.3 °C, the official monthly means +2.8 °C.
- The rise in the Kenyan offset from decade to decade in the NOAA daily maxima (above, +2.3 to +2.8 °C) may have the same cause, and should not be read as the source warming too fast until that is checked.

### How this follows the literature on such comparisons

| The literature asks for | Reference | Done here |
|---|---|---|
| Station maxima defined the same way everywhere, with duplicated and mis-recorded values removed | Yang et al. 2026 | Yes: cleaned daily maxima and official monthly means are used ahead of the NOAA archive |
| Data as independent of the product as possible, and more than one approach | Daly 2006 | Partly. Three kinds of station data are used. None is independent of the product: all come from the stations whose long-term normals shaped its climatology |
| Height of the station set against the height of the cell, and stations far from it screened out | Lopes et al. 2024; Dutra et al. 2020 | Yes, with lapse rates of 4.5, 6.5 and 8.8 °C per km (Dutra et al. 2020; Navarro-Serrano et al. 2020; Córdova et al. 2016) |
| Coastal cells set aside | Lopes et al. 2024 | Yes |
| Stations averaged over an area before a regional figure is given, so clusters do not decide it | Gebrechorkos et al. 2018; Lopes et al. 2024 | Yes: intervals resample one-degree squares, and a median over countries is printed |
| An interval on the bias, not only a number | | Yes for regions and countries. No interval is given for a single station |
| Bias reported with other measures | | Partly: mean absolute difference and the correlation of anomalies are in the station tables |
| Stations that the product could not have used | Daly 2006; Verdin et al. 2020 | **No.** It needs networks outside international exchange |

### What to keep in mind

- **No independent stations.** Every station here reports internationally, or is in the WMO normals. Networks that do not (TAHMO, with several hundred stations in East and West Africa; national networks; the regional climate centres that collect from member states) would be the real test, above all in Kenya. They need an account or a request.
- **Most Kenyan stations are out of reach.** The WMO's station catalogue, OSCAR/Surface, holds no observations but lists the stations that exist. On 23 Nov 2026 it listed 174 land stations in Kenya, 145 of them declared operational, and 126 outside every WMO exchange programme. This comparison reaches 24.
- Where stations are few the comparison says little: DR Congo 6, Somalia 3, South Sudan none.
- The interval for Ethiopia is wide (−0.1 to +2.4 °C over 15 stations): the offset there differs a great deal from station to station.
- A station is a point and a cell is 5.5 km across. The offsets of single stations run from −5 to +5 °C.
- The position of some stations is given only to a tenth of a degree. Marsabit sits on the corner of four cells that differ by 2 °C.
- An earlier version of this page, from the NOAA daily maxima alone, had southern Africa 1.1 °C too cool. That was the fault in the NOAA archive, not in the temperature source.

## What this means for the pipeline

- **The source's level is right over most of sub-Saharan Africa and wrong in a few places.** Kenya (about +3 °C) and Namibia (about −2 °C) are the two that matter. A belt through Chad, Sudan, Uganda and Mozambique is about 1 °C warm.
- **The Kenya cube was the hardest case, not a typical one.** The first run of the pipeline happened to start in the one country where the source is furthest off.
- **The offset is in the climatology, and the providers' tests could not have shown it.** It is consistent with how the product is built: station normals of uncertain date, a regression that reaches up to 300 km where stations are few, and a correction that fades with distance.
- **The weather part of the product is sound.** At the stations used, day-to-day departures correlate with the cleaned station data at 0.85 on average.
- **One shift of the thresholds for all of Africa would be wrong.** Most of the continent needs none.
- **A correction would be one amount per cell and calendar month**, because that is how the level enters the product. The station offsets are a start on such a field, but they are thin where they matter: 24 stations for Kenya, 20 for Namibia. Between stations the correction would be a guess.
- **Minimum temperature from this product carries the same offset**, and more (Parsons et al. 2022). This matters for night temperature and for any daytime temperature built from the two.
- The heat tiers compare daily maximum temperature with crop thresholds that are a few degrees apart. An offset of 2 °C moves a crop across a tier.

**Decided, 24 Nov 2026: the level is corrected**, cell by cell, from the station offsets. A heat measure relative to each place's own normal was considered and rejected, because crop limits are absolute temperatures. How the correction is estimated, how well it does on stations left out, and why it is one shift for the whole year and not one per month, is in [decision 0010](../decisions/0010-correcting-the-temperature-level.md).

Still open:

1. Station data from outside the international exchange, for Kenya first. A request to TAHMO is drafted.
2. Asking the providers. Their notes name a contact.

## Known flaws

- **Impossible temperatures.** A few cells carry values above any temperature recorded on Earth. `acquire` repairs values above 57 °C from their neighbours and counts them. In the Kenya box, 1981 to 2025, it repaired none.
- **Cells in one source only.** Along coasts the two products do not cover exactly the same cells: in the Kenya box 187 cells have rainfall and no temperature, and none the other way round. They are left as they are; a later stage that needs both will have no data there.
- **Lakes.** Both sources hold values over Lake Victoria and Lake Turkana, although the temperature store's description says inland water is no data.
- **The daily range shrinks towards water, so the minimum is too warm on coasts.** The minimum is the maximum less ERA5's daily range, and ERA5's cells are about 30 km wide: on a coast part of each is sea. In the Kenya box the median range (maximum less minimum, 2019) is 3.6 °C in the cells next to the sea, 5.7 °C three to four cells in, 8.9 °C nine to twenty cells in and 10.1 °C beyond. At Mtwapa the source holds a mean maximum of 34.0 °C and a mean minimum of 29.2 °C, a range of 4.7 °C; at Dakar the range is 2.6 °C. In all, 1,133 of the 33,241 Kenyan cells (3.4 %) have a range under 6 °C, 377 of them within four cells of the sea; the others were not located one by one, and the lakes are the likely place. In the Sahel run it is 749 of 151,679 cells (0.5 %). The correction of the level ([decision 0015](../decisions/0015-degree-days.md)) shifts maximum and minimum by the same amount and leaves the range as it is. What it does to degree days: at Mtwapa a minimum 4 °C lower would give 142 degree days above 30 °C a year in place of 195, and 11 % fewer degree days above 10 °C. How much too narrow the range is was measured at stations on 15 Dec 2026: see the next item. Found on 9 Dec 2026 from a question of the CC4A crop-model work. Rerun: `uv run python scripts/daily_range_near_water.py runs/kenya.yaml Mtwapa:-3.925:39.725`.
- **The minimum is too warm almost everywhere, not only on coasts.** Checked on 15 Dec 2026 against the monthly means of the daily minimum that national services report in CLIMAT messages (as republished by Meteostat, CC BY 4.0), 2015 to 2024, at the stations of the offset model's table that Meteostat lists under the same number and that report every calendar month in at least two years: 201 of the table's 634. The source's mean minimum in the station's cell is 2.15 °C above the station's (median); its maximum, at the same stations, is −0.4 to +0.9 °C off by region (median). So the source's day-night range is too narrow by a median of 1.95 °C, and by more than 1 °C at 79 % of the stations. It is narrower in every region (median, minimum's offset less maximum's: West 1.81 °C, Central 1.96, East 2.10, Southern 1.81) and most near the sea (3.13 °C within 10 km, 38 stations; 1.69 °C at 100 km or more, 145 stations). The correction of the level ([decision 0015](../decisions/0015-degree-days.md)) shifts the minimum by the maximum's offset, so after it the minimum stays about 2 °C too warm, and degree days that use the minimum (the sine method) are too high. Not yet worked out: what it does to cycle lengths and heat sums, and whether a station's cell mean is the right comparison for a minimum, which depends more on the station's own site (valley floors, towns) than a maximum does. Pete chose a separate offset for the minimum (15 Dec 2026): [decision 0027](../decisions/0027-minimum-temperature-offset.md). Rerun (fetches about 210 small station files): `cd scripts && uv run python tmin_at_climat_stations.py ../data/inputs/station_offsets_2015_2024.csv 2015 2024 OUT.csv`.
- **Station density changes over time**, so a trend in rainfall may come from the stations and not the climate. The rainfall store's own metadata says so.

## References

Each was looked up by DOI on Crossref on 23 Nov 2026, except the provider's notes and pages, which have no DOI of their own. What was read is stated for each.

- Climate Hazards Center (2025). *CHIRTS-ERA5 README* and the page *CHIRTS-ERA5*. University of California, Santa Barbara. <https://data.chc.ucsb.edu/experimental/CHIRTS-ERA5/aaa.readme.txt>, <https://chc.ucsb.edu/data/chirts-era5>. Dataset DOI <https://doi.org/10.15780/G2F08J>. **Read in full**, 23 Nov 2026. The figures on the page were not seen.
- Funk C, Peterson P, Peterson S, Shukla S, Davenport F, Michaelsen J, Knapp KR, Landsfeld M, Husak G, Harrison L, Rowland J, Budde M, Meiburg A, Dinku T, Pedreros D, Mata N (2019). A high-resolution 1983–2016 Tmax climate data record based on infrared temperatures and stations by the Climate Hazard Center. *Journal of Climate* 32(17): 5639-5658. <https://doi.org/10.1175/JCLI-D-18-0698.1> **Read in part**: abstract, section 2, sections 3c and 3d, sections 4a and 4b, parts of 4c, the opening of section 5 with its first table, and section 6. **Not read**: sections 5b to 5d, the figures, the supplement.
- Verdin A, Funk C, Peterson P, Landsfeld M, Tuholske C, Grace K (2020). Development and validation of the CHIRTS-daily quasi-global high-resolution daily temperature data set. *Scientific Data* 7: 303. <https://doi.org/10.1038/s41597-020-00643-7> **Text read in full.** The figures were not seen. Its validation data file is no longer at the address the paper gives.
- Parsons D, Stern D, Ndanguza D, Sylla MB (2022). Evaluation of satellite-based air temperature estimates at eight diverse sites in Africa. *Climate* 10(7): 98. <https://doi.org/10.3390/cli10070098> **Text read in full.** Its tables and figures could not be read, so the bias at each station is known only as far as the text gives it.
- Funk C and others (2015). The climate hazards infrared precipitation with stations. *Scientific Data* 2: 150066. <https://doi.org/10.1038/sdata.2015.66> **Abstract only.**

Parsons et al. cite a study in northern Ethiopia (Reda et al. 2021) that reports larger errors for CHIRTS there. It was not read.

On the station data and on how to compare a gridded product with stations:

- Yang S, Zhai P, Zhang X, Jiang H, Yuan F, Zhou Z (2026). GLBD-FED: a global first-hand in-situ daily temperature dataset preferentially with a 00:00–24:00 UTC 24 h window (1981–2024). *Earth System Science Data* 18(8): 5739-5758. <https://doi.org/10.5194/essd-18-5739-2026> **Read**: abstract, the passages on the differences from the Global Surface Summary of the Day and on southern Africa, data availability, conclusions. Data: <https://doi.org/10.5281/zenodo.17895292>, CC BY 4.0.
- Daly C (2006). Guidelines for assessing the suitability of spatial climate data sets. *International Journal of Climatology* 26(6): 707-721. <https://doi.org/10.1002/joc.1322> **Abstract only.**
- Lopes FM, Dutra E, Boussetta S (2024). Evaluation of daily temperature extremes in the ECMWF operational weather forecasts and ERA5 reanalysis. *Atmosphere* 15(1): 93. <https://doi.org/10.3390/atmos15010093> **Abstract read by the author of this page; methods read in a literature search made for it.**
- Gebrechorkos SH, Hülsmann S, Bernhofer C (2018). Evaluation of multiple climate data sources for managing environmental resources in East Africa. *Hydrology and Earth System Sciences* 22(8): 4547-4564. <https://doi.org/10.5194/hess-22-4547-2018> **Abstract read by the author of this page; methods and results read in the literature search.**
- Dutra E, Muñoz-Sabater J, Boussetta S, Komori T, Hirahara S, Balsamo G (2020). Environmental lapse rate for high-resolution land surface downscaling: an application to ERA5. *Earth and Space Science* 7(5): e2019EA000984. <https://doi.org/10.1029/2019EA000984> **Abstract only.** Source of 4.5 °C per km (western United States) against the usual 6.5.
- Navarro-Serrano F, López-Moreno JI, Domínguez-Castro F, Alonso-González E, Azorin-Molina C, El-Kenawy A, Vicente-Serrano SM (2020). Maximum and minimum air temperature lapse rates in the Andean region of Ecuador and Peru. *International Journal of Climatology* 40(14): 6150-6168. <https://doi.org/10.1002/joc.6574> **Abstract only.**
- Córdova M, Célleri R, Shellito CJ, Orellana-Alvear J, Abril A, Carrillo-Rojas G (2016). Near-surface air temperature lapse rate over complex terrain in the southern Ecuadorian Andes: implications for temperature mapping. *Arctic, Antarctic, and Alpine Research* 48(4): 673-684. <https://doi.org/10.1657/AAAR0015-077> **Abstract only.** Source of 8.8 °C per km for maximum temperature.
- Meteostat. Documentation, read 23 Nov 2026: <https://dev.meteostat.net>. Data under CC BY 4.0.
- NOAA National Centers for Environmental Information. ETOPO 2022 15 arc-second global relief model, used at one arc-minute. <https://doi.org/10.25921/fd45-gt74>. The DOI resolves to NOAA's record for ETOPO 2022 (checked 23 Nov 2026). The record itself was not read.

- WMO Member Nations (2023). *WMO Climatological Standard Normals for 1991-2020*. NOAA National Centers for Environmental Information, accession 0253808. <https://www.ncei.noaa.gov/archive/accession/0253808> The composite file of maximum temperature was read. The readme and the notes for Region I were **not read**; what the values mean is taken from a search summary of the format document.
- World Meteorological Organization. *OSCAR/Surface*, the catalogue of observing stations. <https://oscar.wmo.int/surface>. Queried on 23 Nov 2026.

No lapse rate measured in East or southern Africa was found. No published station check of CHIRTS-ERA5 itself was found, nor one of CHIRTS for Kenya beyond Kisumu, for Namibia or for South Africa.
