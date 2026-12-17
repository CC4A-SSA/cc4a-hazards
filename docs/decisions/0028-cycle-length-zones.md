# 0028 Zones for the trial medians of cycle length: options

**Status:** Accepted in part. On 16 Dec 2026 Pete switched the zones to the CC4A warmth bands ("Switch to warmth", typed in the CC4A orchestrator session), after the CC4A zones work found them better than Köppen–Geiger in the same held-out test (see *Warmth bands*, below); Köppen–Geiger is superseded for cycle lengths. On 15 Dec 2026 he had chosen "Köppen–Geiger" for the fixed-days crops cowpea, groundnut, soybean and rice, with the rule of 10 season-sites from 3 datasets and the crop's sub-Saharan median as fallback. Built in `calendar` (version 6); see *Built*, below. Every number is **Pending expert review**. A CC4A zone layer for the Climate Data Hub (option a) was handed by Pete to a session of its own ("make a subsession to do that work"). The rest of this record is the options note it was chosen from. Pete's words, typed in the CC4A orchestrator session on 15 Dec 2026:

- asking for zones in place of countries: "it would need to be more sophicated than a by country cycle length needs to be by some meaningful zone that can be generalized like aridity, AEZ, modality, altitude, etc.";
- on the first proposal (the HarvestChoice zones): "the harvest choice aez layer is old and crude, can we do something better? or recreate using better data/", then "Yes, scope them";
- on publishing: "if you rebuild the AEZ layers, I would want to document and publish then on Climate data hub (if a substantial change vs previous edition)."

Every option and number here is **Pending expert review**.

## Context

[Decision 0013](0013-cycle-length-annual-crops.md) gives lowland legumes, oilseeds, sweet potato and yam a fixed number of days from the median of ERA and CAROB trials "by country". Pete asked for zones that mean something agronomically and carry to places without trials. The evidence is 11,196 season-sites of 30 to 400 days with coordinates: 10,723 from CAROB (`scripts/carob_cycle_lengths.py`) and 473 from ERA 2026.1 (stream A3, **internal**; no ERA value is quoted here), with the 5 trials found in both counted once.

**A first test** (`scripts/zone_schemes.py`) zoned the 3,494 season-sites that lie in the Kenya and Sahel run boxes from the pipeline's own stages, and estimated each dataset's season-sites from the other datasets only. No scheme carried better than the crop's own median: the mean absolute error was 16.3 days for the crop median, 15.8 by rainfall modality, 16.3 by an eight-class AEZ, 21.9 by aridity, 24.8 by thermal time and 31.9 by country (with the 10-and-3 rule below). The test cannot separate the schemes: 90 % of those season-sites are in one eight-class zone, and one dataset holds 94 % of the cowpea. **A fair test needs zones at all 11,196 season-sites**, most of them outside the boxes (Rwanda, Tanzania, Uganda, Malawi, Zimbabwe, Ethiopia, southern Nigeria), where the schemes differ most.

## The test each option gets

The same for all three, at all 11,196 season-sites: each dataset's season-sites are estimated from the other datasets' median in the same zone, else the crop's median over sub-Saharan Africa; the measures are the mean absolute error in days against the crop median alone, the share that falls back, and how many crop–zone pairs pass the rule below. A scheme earns its place only if it beats the crop median by more than a few days for the crops it is used for.

**Rule kept: a zone's median is used only with at least 10 season-sites from at least 3 datasets**, else the crop's sub-Saharan median. The dataset part matters more than the count: the cowpea case shows a zone held by one dataset gives that dataset's variety and harvest practice, not the zone's.

## Option a: zones built from the pipeline's own data

In the style of the Global Yield Gap Atlas climate zones (van Wart et al. 2013), which combine growing degree days (base 0 °C), an aridity index and temperature seasonality, plus two things that matter in Africa:

| Variable | From | Years |
|---|---|---|
| Growing degree days, base 0 °C, a year | `dekads`, corrected maximum and minimum (decisions 0010, 0027) | 1991 to 2020 |
| Aridity index: rainfall over Hargreaves reference evapotranspiration (Hargreaves and Samani 1985) | `dekads`: CHIRPS v3 and the corrected temperatures | 1991 to 2020 |
| Temperature seasonality: spread of the monthly means | `dekads` | 1991 to 2020 |
| Rainfall modality: one season or two | `onset` and `calendar` (decision 0011, after Dunning et al. 2016) | 1981 to 2025 |
| Altitude | ETOPO 2022 | — |

For the trial medians the classes have to be coarse (the rule above leaves little room): for example four bands of degree days, four of aridity and the two modalities, 32 zones at most. A finer version (the Atlas uses 10 by 10 by 3) would be the one to publish.

**What it takes.** The source cubes are not sharded, so any point costs whole chunks of 128 days by 300 by 300 cells.

| Scope | Points or cells | Chunk reads | Download | Time at 1 to 9 s a chunk |
|---|---|---|---|---|
| The season-sites outside the boxes, climate only (1991 to 2020) | 1,199 cells (6,276 coordinate pairs), in 12 to 13 tiles per variable | about 3,300 | about 17 GB | 1 to 8 h |
| The same with modality (1981 to 2025) | as above | about 4,900 | about 25 GB | 1.5 to 12 h |
| Africa south of the Sahara, every cell (needed to publish) | about 30 tiles per variable | about 11,600 | about 35 to 55 GB | 3 to 30 h |

Sizes are from the mean chunk of the seven-site extract (15 Dec 2026), so ±50 %. On this machine an Africa-wide run would also need about 17 GB of daily copies and, scaled from the Sahel box (about six times larger), about half an hour for `dekads` and a few hours for the two offset stages. ETOPO for the points or for Africa is a further read from NOAA (tens to a few hundred MB). **Each of these downloads needs Pete's yes.**

- **For:** the zones and the pipeline's cells come from the same data and code, at 5 km, with the corrected temperatures; modality is in it; it is the only option that gives CC4A a layer of its own to publish.
- **Against:** the largest cost; the class breaks are our choice and need their own test; the length of growing period here would be rainfall-only (onset to cessation), not a water balance.

## Option b: published layers, as a quick test

| Layer | Version | Licence | File, size | Grid, years, inputs |
|---|---|---|---|---|
| Global Aridity Index and ET0 database (Zomer et al. 2022) | **v3.1**, 17 Jul 2025 (Figshare 10.6084/m9.figshare.7504448.v7). v3.0, the one the paper cites, is deprecated by its authors: an error in net longwave radiation made it too dry | CC BY 4.0 (DataCite) | `Global-AI_ET0__annual_v3_1.zip`, 646 MB | 30″; 1970 to 2000; WorldClim 2.1 |
| Köppen–Geiger maps (Beck et al. 2023) | Corrected record, 14 Jan 2026 (Figshare 10.6084/m9.figshare.21789074.v2) | CC BY 4.0 (DataCite; the authors' web page links CC BY-NC 4.0, which disagrees: the deposit's licence is the one taken) | `koppen_geiger_tif.zip`, 131 MB, with 1991 to 2020 as its own map | 1 km; temperature from WorldClim 2, CHELSA 1.2 and 2.1, precipitation from those and CHPclim, moved to the period with CRU TS and GPCC |

The name of the 1 km file inside the Köppen–Geiger zip differs between the paper and the 2026 record; it is read when the zip is opened.

- **For:** cheap (about 0.8 GB), citable, and the whole test can be run in a day.
- **Against:** the aridity index is for 1970 to 2000; Köppen–Geiger classes are general climate types, not built for crops; neither gives modality; nothing new to publish.

## Option c: FAO GAEZ

- **GAEZ v4 (2021) is not usable** for CC BY outputs. FAO's data catalog lists nearly all its layers under CC BY-NC-SA 4.0 (the simplified 33-class AEZ under CC BY-SA 4.0), and its historical climate is CRU TS for 1981 to 2010. The model documentation (FAO 2021) is CC BY-NC-SA 3.0 IGO.
- **GAEZ v5 (2025) is.** FAO's catalog lists its AEZ classification under **CC BY 4.0**. Its historical climate is AgERA5, in 20-year means; the AEZ maps use 2001 to 2020. Files (sizes from the server, 15 Dec 2026):

| Layer | File | Size |
|---|---|---|
| AEZ, 33 classes, about 10 km | `GAEZ-V5.AEZ33.tif` | 0.7 MB |
| AEZ, 33 classes, about 1 km | `GAEZ-V5.AEZ33-1KM.tif` | 33 MB |
| AEZ, 57 classes, about 1 km | `GAEZ-V5.AEZ57.tif` | 33 MB |

  All at `https://storage.googleapis.com/fao-gismgr-gaez-v5-data/DATA/GAEZ-V5/MAP/`. Thermal zones and length of growing period are published beside them at about 10 km.

- **For:** FAO's own recent recreation of the AEZ, from a better climate record than HarvestChoice's, CC BY, a few MB, and it already has the thermal regime and a water-balance growing period. It is the "something better" Pete asked for, made by others.
- **Against:** its classes mix climate with soil, terrain and land cover, so some zones split for reasons that do not touch cycle length; AgERA5 is not the pipeline's climate, so a cell's GAEZ zone and its pipeline values can disagree; 33 or 57 classes are too many for the rule above unless merged.

## Publishing a rebuilt layer on the Climate Data Hub

This applies to option a only: b and c are already published by their producers, and the Hub can link them.

**Against the previous edition.** The previous edition Pete names is the HarvestChoice AEZ (HarvestChoice and IFPRI 2015). Option a would be built to the same eight classes (warm or cool by four moisture regimes) as well as to its own. Proposed test of "substantial change", for Pete to accept or change:

- **Substantial** if at least 10 % of the crop area of sub-Saharan Africa (MapSPAM 2020 physical area), or of its land cells where crop area is not used, changes class, or if any class gains or loses at least 25 % of its area; reported as a map and by country.
- Two cautions: part of any change is method, not data (a rainfall-only growing period against a water balance), and the HarvestChoice layer has to be downloaded for the comparison (Harvard Dataverse, version 3.1, CC0; the GeoTIFF zip `AEZ5 AEZ8 AEZ16 r2.0 - TIF.zip` is 69 kB, the CSV zip 4.3 MB): that needs Pete's yes.
- Since GAEZ v5 now exists, the comparison that matters for a user is with GAEZ v5 as well. It is proposed to report both.

**What publishing needs:**

1. **An Africa-wide layer** (option a, third row of the cost table), not the two boxes.
2. **Versioning**: a dated release (for example `2026.12`), with the run settings, stage keys and the pinned source revisions in its provenance, as the pipeline already writes them.
3. **Licence**: code MIT, data CC BY 4.0. Four rows of the [licence register](../data/licences.md) are still open and must be closed first: the Climate Hazards Center's own terms for CHIRPS v3, ETOPO 2022 (now a covariate of both temperature offsets), NOAA GSOD and the WMO normals (station checks behind the maximum's offset).
4. **A record that passes the Hub's review rules** (hazards_prototype `metadata/cdh/submissions/v2026.11/review-concerns.md`), among them:
   - a plain title naming what the layer holds and its sources, for example "Agro-climatic zones of Africa south of the Sahara from CHIRPS v3, CHIRTS-ERA5 and ETOPO 2022, 1991–2020";
   - keywords for each kind of value (degree days, aridity, temperature seasonality, rainy seasons, altitude) and each source;
   - broad intended uses (grouping places for scoping and prioritisation, stratifying trials and surveys, transferring crop calendars and practice evidence between similar places);
   - not-recommended uses that say the scale first: 5 km climatology, for regional scoping and grouping, not for a field or a farm decision; the class breaks are a choice;
   - one attribution line crediting every parent and its producer (CHIRPS v3 and CHIRTS-ERA5, Climate Hazards Center; ERA5, ECMWF and Copernicus; ETOPO 2022, NOAA NCEI; the station data behind the offsets: Meteostat and CLIMAT reports, NOAA GSOD, GLBD-FED, WMO normals);
   - `citation` for this layer only, with the method papers (van Wart et al. 2013, Hargreaves and Samani 1985, Dunning et al. 2016, Hengl et al. 2007) in related publications;
   - every parent linked by its exact version or DOI, and each script at the commit that ran it (this repository would need that commit pushed);
   - a worked example of one cell's zone, and separate notes on the coastal minimum (decision 0025), the temperature offsets and the rainfall-only growing period.
   No administrative totals are made, so the rules on GAUL and on disputed areas do not apply.

## Results of the test of options b and c (15 Dec 2026)

Run on Pete's approval, typed in the orchestrator session on 15 Dec 2026: "Yes, H may" (the three files below and the test, nothing else). Files, each in its own folder under `inputs/` in the data root with a `source.json` (URL, version, size, SHA-256; the two Figshare files match Figshare's MD5):

| Layer | File | Bytes | SHA-256 |
|---|---|---|---|
| GAEZ v5 AEZ, 33 classes, ~10 km | `GAEZ-V5.AEZ33.tif` | 733,312 | `a9cfb0a7f0bfe907…` |
| Global Aridity Index v3.1 | `Global-AI_ET0__annual_v3_1.zip` (uses `ai_v31_yr.tif`) | 645,783,906 | `a661a94f1c69077a…` |
| Köppen–Geiger, corrected 2026 | `koppen_geiger_tif.zip` (uses `1991_2020/koppen_geiger_0p00833333.tif`) | 130,618,411 | `bb84453d4541f1a0…` |

`scripts/zone_layers_test.py` read the three layers at all 11,196 season-sites (27 fell on no data in one of them) and ran the held-out test with the 10-and-3 rule. Mean absolute error in days, each dataset estimated from the others:

| Crop (season-sites, datasets) | Crop median | Country | GAEZ33 | GAEZ, climate classes | Aridity | Köppen–Geiger | GAEZ thermal × aridity | Köppen × aridity |
|---|---|---|---|---|---|---|---|---|
| Maize (2,522; 104) | 20.9 | 20.3 | 24.7 | 25.4 | 23.7 | 21.0 | 27.8 | 22.3 |
| Cassava (1,577; 1,202) | 18.7 | 18.7 | 18.9 | 18.8 | 18.7 | 18.7 | 18.8 | 18.7 |
| Groundnut (1,458; 11) | 23.7 | 23.7 | 23.8 | 23.7 | 24.3 | 24.1 | 24.4 | 24.0 |
| Cowpea (1,399; 67) | 43.9 | 59.2 | 41.1 | 40.1 | 49.1 | **37.0** | 47.9 | 42.2 |
| Soybean (686; 26) | 18.7 | 18.8 | 18.1 | 18.2 | 17.4 | 18.5 | 17.7 | 18.2 |
| Common bean (377; 37) | 17.9 | 17.4 | 17.5 | 17.9 | 18.0 | 16.6 | 17.4 | 16.1 |
| Rice (201; 15) | 17.5 | 17.5 | 17.4 | 17.2 | 16.6 | 17.3 | 16.8 | 16.7 |
| Sorghum (154; 48) | 16.8 | 14.4 | **14.1** | 14.1 | 15.7 | 15.3 | 15.3 | 15.9 |
| **All crops, weighted** | **24.3** | 26.5 | 24.8 | 24.9 | 25.9 | **23.1** | 26.9 | 24.3 |
| **Fixed-days crops** (cowpea, groundnut, soybean, rice) | **30.0** | 35.7 | 28.9 | 28.5 | 31.9 | **27.5** | 31.5 | 29.3 |
| Crop-zone pairs passing 10-and-3, fixed-days crops | — | 13 of 66 | 17 of 38 | 14 of 27 | 12 of 14 | 14 of 28 | 17 of 57 | 19 of 50 |

Wheat, pearl millet and potato are left out of the table: the rule leaves them on the crop median under every scheme (wheat has 4 datasets).

- **Zones help little.** Over all crops only Köppen–Geiger beats the crop median, by 1.2 days; for the fixed-days crops by 2.5 days, almost all of it in cowpea (43.9 to 37.0). GAEZ helps sorghum (16.8 to 14.1). Elsewhere every scheme is within about a day of the crop median, or worse.
- **Country is the worst** for the fixed-days crops (35.7 days), as in the first test.
- **Most of the spread is between datasets**, not places: variety, management and how harvest was recorded. A zone cannot reach it.
- **GAEZ v5 at 10 km mixes in soil and land.** A third of the season-sites (3,710) fall in its class "land with severe soil/terrain limitations", and 509 in "dominantly built-up land": classes that say nothing about climate. Its own thermal and moisture layers would avoid that, but they were not part of this download.
- **Maize stays on thermal time** (decisions 0018, 0023): no zone beat its crop median here either.

## Recommendation

Updated after the test, for Pete to pick:

1. **For the fixed-days crops, Köppen–Geiger 1991–2020 zones** (Beck et al. 2023, corrected 2026; CC BY 4.0; 1 km), with the 10-and-3 rule and the crop's sub-Saharan median as fallback. It is the only scheme that beats the crop median overall and for the fixed-days crops. The gain is modest (2.5 days) and mostly in cowpea.
2. **The plain crop median is the honest alternative**: about as good everywhere else, with nothing to explain. Pete may prefer it given how small the gain is.
3. **Not GAEZ v5 at 10 km**: a third of the trial sites land in soil or land-use classes. Testing GAEZ's own thermal and moisture layers would be one more small download, if Pete wants GAEZ kept in play.
4. **Option a is not justified by the cycle lengths**: no climate zoning tested so far, the pipeline's own included, carries much better than the crop median. It stands or falls on whether Pete wants a CC4A zone layer on the Climate Data Hub for other uses; the scoping above holds if so.
5. **Thermal time and day length stay** for maize and the West African landraces (decisions 0013, 0018, 0023).
6. **The rule stays at 10 season-sites from 3 datasets.** Without the dataset part, single datasets set whole zones (cowpea).

## Built

On 15 Dec 2026, from the test's season-sites:

- **`scripts/cycle_zone_inputs.py`** writes the two inputs, kept under `inputs/` in the data root and pinned by SHA-256 in the run settings (`cycle_zones`), not in git: the table of medians by crop and Köppen–Geiger class (planting to harvest, with season-sites, datasets and whether the zone passes the rule), with one row per crop for all of sub-Saharan Africa; and the class of every 0.05° cell of Africa, the class most of its 1 km pixels hold (`gdalwarp -r mode`).
- **`calendar` (version 6)** gives cowpea, groundnut, soybean and rice the median of the cell's zone where it passes, else the sub-Saharan median (`cycle_source` 9, `trial_zone`, and 10, `trial_africa`), less the crop's harvest gap from decision 0013, point 4, now a column of the methods table: cowpea 7 days, groundnut 10 (7 to 14), soybean 17 (14 to 21), rice none chosen (0013 gives none).
- **A trial is zoned by its own 1 km pixel, a cell by its majority class**; near a zone's edge the two can differ.

What moved (first season unless said; cells counted alike):

| Crop | Before (Concern sums or default), days | After, median (range), days | Cells on their own zone, Kenya / Sahel |
|---|---|---|---|
| Cowpea | 70 | 70 (68 to 74; 117 to 134 in Kenya's highland zones) | 78 % / 69 % |
| Groundnut | 128 | 110 (106 to 111) | 75 % / 69 % |
| Soybean | 122 | 104 (97 to 104; 123 to 147 in Kenya's highlands) | 40 % / 48 % |
| Rice | 150 | 130 (120 to 145) | 75 % / 69 % |

- **Groundnut's shorter season lowers its heat sums**: in the Sahel the median season degree days above 30 °C fall from 102 to 81, the share of seasons above the two-slope break (300) from 11.4 to 6.6 %, and none is left above the limit of validity (600; 16 cell-years before). In Kenya's second season, from 0.6 % above 300 to none. Its season rainfall falls with the shorter window (Sahel median 631 to 567 mm).
- **ERA in the medians**: the zone table holds medians from ERA 2026.1 rows (473 of 11,196 season-sites), and the lengths above derive from it. Pete, 16 Dec 2026: "Public, attribute": these may be published with attribution; the pooled site table stays internal. ERA values: Evidence for Resilient Agriculture, release 2026.1 (Rosenstock et al., doi:10.7910/DVN/C3YBNN), CC BY 4.0; see the [licence register](../data/licences.md).

## Warmth bands (16 Dec 2026)

**The zones are now the CC4A warmth bands** for cowpea, groundnut, soybean and rice, with the same rule (10 season-sites from 3 datasets) and the same fallback (the crop's sub-Saharan median), and the harvest gaps above. Maize stays on thermal time.

- **Definition, in one place**: the CC4A zones work (repository `cc4a-zones`, its decision 0001, Pending expert review) defines them: growing degree days above 0 °C a year over 1991 to 2020 (one sine wave a day between the corrected minimum and maximum, decisions 0015, 0010, 0027), as a mean daily temperature (divided by 365.25), in four bands: below 15, 15 to 20, 20 to 25, and 25 °C or more. The 15 and 20 °C lines are FAO's; 25 °C splits the hot lowlands.
- **Why**: in the held-out test of this record, at 11,138 season-sites, the warmth bands gave a mean absolute error of 21.0 days for the fixed-days crops against 27.5 for Köppen–Geiger and 30.7 for the crop median (18.7 against 23.2 and 24.6 over all crops), falling back to the crop median for 1 % of season-sites. Splitting the bands further by dryness or rainy seasons made it worse. Most of the gain is cowpea, which runs about 76 days in the hot band and 120 to 126 in the cooler ones, across many datasets; soybean is slightly worse than with the crop median. Moving all band edges by 1 °C either way changed the error little.
- **One definition, in this package.** `cc4a_hazards.zones` holds it (`yearly_degree_days`, `warmth_band`, `warmth_bands`, with `dekad_mean_lengths` and `per_dekad_of_year`), written to the zones work's formula, and that work imports it when its code moves in as a stage (Pete, 16 Dec 2026: "Move it after"). The calendar works the bands out from the run's own dekadal cube, which therefore holds degree days above 0 °C (`degree_day_bases_c` now starts at 0). Only the table of medians is an input: `scripts/cycle_zone_inputs.py thermal4` makes it from the zones work's season-sites with their bands. The calendar also still takes a zone grid file, for any other scheme with codes 1 to 255.
- **Built**: `calendar` version 7 (Kenya `11b42d58af077b33`, Sahel `d2197560c0e2c0b2`) and `seasons` (Kenya `1799fe0f2f9b408a`, Sahel `dadd3d3ae23812d3`).

What moved against the Köppen–Geiger calendar (first season unless said; share of cells):

| Crop | Köppen–Geiger, median days | Warmth bands, days by band (≥25 / 20–25 / 15–20 °C) | Sahel, Kenya |
|---|---|---|---|
| Cowpea | 70 | 69 / 113 / 119 | Sahel 98 % at 69; Kenya 50 % at 69, 37 % at 113, 10 % at 119 |
| Groundnut | 110 | 98 / 114 / 130 | Sahel 98 % at 98; Kenya 50 % / 37 % / 10 % |
| Soybean | 104 | 101 / 103 / 131 | Sahel 98 % at 101 |
| Rice | 130 | 132 / 120 / (Africa median) | Sahel 98 % at 132 |

- **Groundnut heat**: with the Sahel season down to 98 days, the share of groundnut seasons above the two-slope break (300 season degree days) falls from 6.6 to 3.3 %, and the median from 81 to 73; none is above 600. In Kenya's second season the median falls from 71 to 58.
- **Kenya now separates hot lowlands from cool highlands** for all four crops, where Köppen–Geiger put most of Kenya in one tropical class.

## Rerun

```bash
uv run python -I scripts/carob_cycle_lengths.py EXTRACTED_DIR OUT_DIR
uv run python scripts/zone_schemes.py SITES.csv OUT_DIR runs/kenya.yaml runs/sahel.yaml
uv run python scripts/zone_layers_test.py SITES.csv OUT GAEZ-V5.AEZ33.tif ai_v31_yr.tif koppen_geiger_0p00833333.tif
uv run python scripts/cycle_zone_inputs.py thermal4 ../cc4a-zones/data/zones/test/site_zones.csv ../cc4a-zones/data/zones/classes.zarr INPUTS_DIR
```

`SITES.csv` is the pooled table; it holds internal ERA rows and is kept under the data root, not in git.

## References

Journal articles checked on Crossref and datasets on DataCite, 15 Dec 2026; FAO catalog entries read through its API the same day.

- van Wart, J. and others (2013). Use of agro-climatic zones to upscale simulated crop yield potential. *Field Crops Research* 143, 44–55. doi:10.1016/j.fcr.2012.11.023
- Zomer, R. J., Xu, J. and Trabucco, A. (2022). Version 3 of the Global Aridity Index and Potential Evapotranspiration Database. *Scientific Data* 9, 409. doi:10.1038/s41597-022-01493-1. Data v3.1 (2025): doi:10.6084/m9.figshare.7504448.v7
- Beck, H. E. and others (2023). High-resolution (1 km) Köppen-Geiger maps for 1901–2099 based on constrained CMIP6 projections. *Scientific Data* 10, 724. doi:10.1038/s41597-023-02549-6. Data, corrected 2026: doi:10.6084/m9.figshare.21789074.v2
- FAO (2021). *Global Agro-ecological Zones version 4 (GAEZ v4): model documentation*. doi:10.4060/cb4744en
- FAO GAEZ v5 (2025), AEZ classification, FAO data catalog: <https://data.apps.fao.org/catalog/> (entries "AEZ classification by climate, soil, terrain, land cover … GAEZ v5"); documentation <https://github.com/un-fao/gaezv5/wiki>
- HarvestChoice and International Food Policy Research Institute (2015). Agro-Ecological Zones for Africa South of the Sahara, version 3.1. Harvard Dataverse, CC0. doi:10.7910/DVN/M7XIUB
- Hargreaves, G. H. and Samani, Z. A. (1985). Reference crop evapotranspiration from temperature. *Applied Engineering in Agriculture* 1, 96–99. doi:10.13031/2013.26773
- Dunning, C. M., Black, E. C. L. and Allan, R. P. (2016). The onset and cessation of seasonal rainfall over Africa. *Journal of Geophysical Research: Atmospheres* 121. doi:10.1002/2016JD025428
- Hengl, T., Heuvelink, G. B. M. and Rossiter, D. G. (2007). About regression-kriging: from equations to case studies. *Computers & Geosciences* 33, 1301–1315. doi:10.1016/j.cageo.2007.05.001
- Sacks, W. J. and others (2010). Crop planting dates: an analysis of global patterns. *Global Ecology and Biogeography* 19, 607–620. doi:10.1111/j.1466-8238.2010.00551.x
