# A Kenya cube

You will copy three years of daily rainfall and maximum temperature for Kenya, reduce them to ten-day steps, and read the result from Python and from R.

You need an internet connection and about 100 MB of free disk. It takes about a minute.

## 1. Say where data goes

```bash
export CC4A_HAZARDS_DATA=$PWD/data
mkdir -p data
```

`data/` inside the repository is ignored by git. Any directory on a local disk will do.

## 2. Copy the daily data

```bash
uv run cc4a-hazards --verbose acquire runs/kenya-smoke.yaml
```

This reads the two source cubes over HTTPS, at the commits pinned in the run file, for the run's box and years. It checks the data as it goes and stops if a check fails. The last line it prints is the output directory:

```text
built  /…/data/kenya-smoke/acquire/6b99b8d7f9a0186c
```

Run the same command again. It prints `up to date` and does nothing: the output for these settings is there.

## 3. Build the dekadal cube

The cube also needs minimum temperature, for degree days, so `acquire-tmin` copies it. And it counts hot days on corrected maximum temperature, so the correction comes first. `kenya-smoke.yaml` sets no correction: `tmax-offset` writes an offset of 0 and says so. `runs/kenya.yaml` corrects the source as [decision 0010](../decisions/0010-correcting-the-temperature-level.md) describes; that needs the station table in `inputs/` under the data root.

```bash
uv run cc4a-hazards --verbose acquire-tmin runs/kenya-smoke.yaml
uv run cc4a-hazards --verbose tmax-offset runs/kenya-smoke.yaml
uv run cc4a-hazards --verbose dekads runs/kenya-smoke.yaml
```

```text
built  /…/data/kenya-smoke/acquire-tmin/d3868a2ffb72e281
built  /…/data/kenya-smoke/tmax-offset/d7d8acb244c0af16
built  /…/data/kenya-smoke/dekads/e3a782d43a0dc8a4
```

The directory holds `dekads.zarr` and `provenance.json`. Open the second in a text editor: it records the settings, the source commits, the code version and what the stage found.

## 4. Read the cube from Python

```bash
uv run python
```

```python
import xarray as xr

cube = xr.open_zarr("data/kenya-smoke/dekads/e3a782d43a0dc8a4/dekads.zarr")
cube
```

The cube has 108 time steps (36 dekads a year for three years), 210 by 170 cells, a `threshold` dimension with one step per rung of the temperature ladder, and a `base` dimension with one step per degree-day base.

Rainfall in the long rains of 2022, March to May, at a cell near Nairobi:

```python
rain = cube.rain_sum.sel(lat=-1.3, lon=36.8, method="nearest")
float(rain.sel(time=slice("2022-03-01", "2022-05-31")).sum())
```

```text
225.2
```

Days above 30 °C in the same months, at a cell near Garissa:

```python
hot = cube.hot_days.sel(threshold=30, lat=-0.45, lon=39.65, method="nearest")
int(hot.sel(time=slice("2022-03-01", "2022-05-31")).sum())
```

```text
92
```

Any season, at any rung, is a sum like this one. Nothing goes back to daily data.

!!! warning "The temperatures read hot"
    Against weather stations in Kenya the temperature source is about 2 to 3 °C too warm, so counts of hot days are too high. See [the daily sources](../data/daily-sources.md#against-weather-stations). Do not use the counts for results until that is settled.

## 5. Read the cube from R

With the `terra` package:

```r
library(terra)

store <- "data/kenya-smoke/dekads/e3a782d43a0dc8a4/dekads.zarr"
rain  <- rast(paste0('ZARR:"', store, '":/rain_sum'))
rain
```

This needs a `terra` built on a recent GDAL. Tested on 23 Nov 2026: the GDAL 3.11 command line reads the store, with its grid, units, scale and no-data value. `terra` 1.9.34 built on GDAL 3.8.5 does not: that GDAL predates the final Zarr version 3 format. Check yours with `terra::gdal()`.

If your R cannot open the store, write one variable to a GeoTIFF with a recent GDAL and read that:

```bash
gdal_translate -of COG -co COMPRESS=DEFLATE \
  'ZARR:"data/kenya-smoke/dekads/e3a782d43a0dc8a4/dekads.zarr":/rain_sum' rain_sum.tif
```

```r
rain <- rast("rain_sum.tif")   # 108 layers, one per dekad, in mm
global(rain[[1]], "mean", na.rm = TRUE)
```

```text
           mean
rain_sum_1 27.2
```

The same number from Python is `float(cube.rain_sum.isel(time=0).mean())`, 27.2 mm.

## 6. Change a setting

Open `runs/kenya-smoke.yaml`, delete the last rung of `heat_thresholds_c` (46), and run the stages again:

```bash
uv run cc4a-hazards acquire runs/kenya-smoke.yaml
uv run cc4a-hazards acquire-tmin runs/kenya-smoke.yaml
uv run cc4a-hazards tmax-offset runs/kenya-smoke.yaml
uv run cc4a-hazards dekads runs/kenya-smoke.yaml
```

`acquire`, `acquire-tmin` and `tmax-offset` are up to date: the ladder does not affect them. `dekads` is rebuilt, from the copy on disk, under a new key. Put the rung back and run `dekads` once more: the first cube is still there, so it is up to date at once.

## Next

- [What the cube holds](../data/dekadal-cube.md)
- [What the sources are, and how far to trust them](../data/daily-sources.md)
- [Rerun or rebuild a stage](../how-to/rerun-a-stage.md)
- `runs/kenya.yaml` is the same box for 1981 to 2025.
