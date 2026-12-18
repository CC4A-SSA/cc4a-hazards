# Set up a machine

## Install uv

uv installs per user and needs no admin rights:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Install the pipeline

```bash
git clone https://github.com/CC4A-SSA/cc4a-hazards.git
cd cc4a-hazards
uv sync
```

## Say where data lives

Paths differ between machines, so they are not in the settings files. Set one environment variable, for example in your shell profile:

```bash
export CC4A_HAZARDS_DATA=/path/to/data
```

The pipeline writes everything under that directory, as `<run name>/<stage>/<key>/`. See [stage outputs](../reference/outputs.md). The directory must be on a local or mounted file system, not an object store. A `data/` directory inside the repository is ignored by git and works for a laptop.

Room needed, measured on the Kenya runs: see [the dekadal cube](../data/dekadal-cube.md#size-and-time).

## Add the crop temperature table

The `calendar`, `seasons` and `perennials` stages need the crop temperature table transcribed from Concern Worldwide (2017). Its terms do not allow publishing it, so it is not in this repository. Put the checked transcription at `$CC4A_HAZARDS_DATA/reference/crop_temperature_concern2017.csv`, or point `CC4A_HAZARDS_CROP_TABLE` at it. See [crop temperature thresholds](../data/crop-temperature-thresholds.md) for how to build and check it. Without it those stages stop with a message. The tests run on a made-up stand-in table and do not need it.

## Shared servers

On a shared node the login shell may export `PROJ_DATA`, `GDAL_DATA` or `GDAL_DRIVER_PATH` for a system install. Those break the libraries bundled in the environment. Always start the pipeline with `uv run`, and unset the three variables first if a coordinate-system error appears.

Cap numerical threads so one process does not take every core:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
```
