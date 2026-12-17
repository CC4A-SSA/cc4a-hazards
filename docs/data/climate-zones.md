# Climate zones

The `zones` stage groups every cell of a run with places of similar climate for crops, over the climate years 1991 to 2020. How and why: [decision 0029](../decisions/0029-cc4a-climate-zones.md). Every class limit is **Pending expert review**.

## What the stage writes

`zones.zarr`, one value per cell on the run's grid. Classes are 16-bit integers with 0 for no value; values are 32-bit floats with NaN for no value. A cell without a value in every dekad of the year has neither.

| Variable | What | Unit |
|---|---|---|
| `cc4a32` | The CC4A named zone: warmth band × 100 + dryness class × 10 + rainy seasons, for example 421 = hot, semi-arid, one rainy season | code |
| `thermal4` | Warmth band, defined in `cc4a_hazards.zones`: 1 cool (mean temperature 15 °C or less), 2 moderately cool (15 to 20), 3 warm (20 to 25), 4 hot (above 25) | code |
| `moisture4` | Dryness, UNEP's aridity classes: 1 arid (below 0.2), 2 semi-arid (0.2 to 0.5), 3 dry sub-humid (0.5 to 0.65), 4 humid (0.65 or more) | code |
| `modality` | Rainy seasons a year, 1 or 2 | code |
| `gyga` | Global Yield Gap Atlas climate zone, the atlas's class limits: degree-day class × 1000 + (aridity class − 1) × 100 + seasonality class | code |
| `aez_fao` | FAO/TAC agro-ecological zone in HarvestChoice's eight classes: 1 to 4 warm humid to warm arid, 5 subtropical, 6 to 9 cool humid to cool arid | code |
| `gdd0` | Growing degree days above 0 °C a year | K d |
| `rain_mm`, `pet_mm` | Rainfall and Hargreaves reference evapotranspiration a year | mm |
| `aridity` | `rain_mm` / `pet_mm` | 1 |
| `tmean_c` | Mean temperature | °C |
| `tseason_c` | Standard deviation of the twelve monthly mean temperatures | °C |
| `tmin_month_sl_c` | Coldest monthly mean brought to sea level (0.55 °C per 100 m) | °C |
| `lgp_days`, `lgp_tmean_c` | Length of the growing period a year, and its mean temperature | d, °C |
| `regime`, `harmonic_ratio` | Rainfall regime of the `onset` stage (0 dry, 1 one season, 2 two) and the ratio behind it | 1 |
| `height_m` | Mean ETOPO 2022 height of the cell | m |
| `country` | Country index of the `zone_countries` grid; its `iso3` attribute names each index, 1 first. 0 outside | code |

The `dekads` stage must hold degree days above 0 °C (`degree_day_bases_c` includes 0) and every dekad of 1991 to 2020; the stage refuses a cube that does not.

The setting `zone_countries` (optional) names a country grid under `inputs/` in the data root, a NumPy `.npz` made by `scripts/zone_countries.py` from FAO GAUL 2024, pinned by its SHA-256. Cells outside its countries get no values and no classes. Without it every land cell of the box gets zones.

## What it reads

The run's dekadal cube (rainfall from CHIRPS v3, maximum and minimum temperature from CHIRTS-ERA5 corrected by decisions 0010 and 0027), the `onset` stage's regime, and ETOPO 2022 through the relief tile cache.

## The release for the Climate Data Hub

`scripts/export_layers.py` writes the layers of a run with `zone_countries` set to Africa south of the Sahara as Cloud Optimized GeoTIFFs with legend tables, and `scripts/check_release.py` re-reads the facts the Hub record quotes from those files. The named zones lead the record (Pete, 16 Dec 2026: "CC4A named zones"). Nothing is uploaded by these scripts.

## Known limits

- **The humid class is broad.** UNEP's humid class takes in the moist savannas and the forest belt: over Africa south of the Sahara, hot, humid, one rainy season holds 31 % of the crop area. A split at an aridity index of 1.0 is a possible later change.
- **Dryness is relative.** Hargreaves uses temperature and radiation, not wind or humidity.
- **The Atlas zones crowd at Africa's warm end**: 51 % of the crop area falls in its warmest degree-day class.
- **The growing period is a 100 mm bucket**, without soils.
- **Coasts and lake shores**: the source's minimum stays too warm there ([decision 0025](../decisions/0025-minimum-near-water-flag.md)).
