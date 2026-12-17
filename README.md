# cc4a-hazards

Observed climate-hazard pipeline for the CC4A (Carbon Crediting for Adaptation) baseline in sub-Saharan Africa: how often drought and heat hit each crop, and how much production is exposed.

> **Status: early.** Ten stages are built: `acquire`, `acquire-tmin`, `tmax-offset`, `tmin-offset`, `dekads`, `onset`, `calendar`, `zones`, `seasons` and `perennials`. They have been run for Kenya and a Sahel box, 1981 to 2025. `probability`, `exposure`, `admin` and `publish` are not built yet. No results are published. The `calendar`, `seasons` and `perennials` stages need a crop temperature table that is not in this repository: see [setting up a machine](docs/how-to/set-up-a-machine.md#add-the-crop-temperature-table). See the [phases](docs/explanation/pipeline.md#phases).

## What it does, and will do

| Stage | Does | Built |
|---|---|---|
| `acquire` | Copy the pinned daily rainfall (CHIRPS v3) and temperature (CHIRTS-ERA5) cubes for the run's box, and check them | yes |
| `acquire-tmin` | Copy the pinned daily minimum temperature for the same box, and check it | yes |
| `tmax-offset` | Estimate the offset of the temperature source in every cell, from station offsets | yes |
| `tmin-offset` | The same for the daily minimum | yes |
| `dekads` | Reduce daily data to ten-day sums, counts and degree days, temperature corrected | yes |
| `onset` | Find each cell's rainy seasons and their onset and cessation every year | yes |
| `calendar` | Build the season calendar: start, length, seasons and weights per cell | yes |
| `zones` | Climate zones of every cell: warmth, dryness, rainy seasons, growing period | yes |
| `seasons` | Sum the dekadal cube over each season window, per crop and year | yes |
| `perennials` | Windows, percentile drought tiers and damage flags per harvest for perennial crops | yes |
| `probability` | Classify seasons by severity and combine seasons by weight | no |
| `exposure` | Multiply hazard probability by crop production (MapSPAM 2020) | no |
| `admin` | Total the results by administrative unit | no |
| `publish` | Run release checks, record versions and upload | no |

## Quick start

You need [uv](https://docs.astral.sh/uv/). It installs Python and every dependency from the lockfile.

```bash
uv sync
uv run cc4a-hazards info runs/kenya-smoke.yaml
uv run cc4a-hazards stages
```

Build a small cube of real data, three years over Kenya. It needs an internet connection, about 100 MB of disk and under a minute:

```bash
export CC4A_HAZARDS_DATA=/path/to/data
uv run cc4a-hazards --verbose acquire runs/kenya-smoke.yaml
uv run cc4a-hazards --verbose acquire-tmin runs/kenya-smoke.yaml
uv run cc4a-hazards --verbose tmax-offset runs/kenya-smoke.yaml
uv run cc4a-hazards --verbose dekads runs/kenya-smoke.yaml
```

The [Kenya tutorial](docs/tutorials/kenya-cube.md) shows how to read the result from Python and from R.

Run the checks:

```bash
make check
```

## Layout

```
src/cc4a_hazards/   the package
runs/               one settings file per run
tests/              unit tests on synthetic data: no network, no third-party data
docs/               documentation and decision records
scripts/            repository checks
```

Data never goes in git. Each machine sets `CC4A_HAZARDS_DATA` to its data directory.

## Documentation

```bash
make docs-serve
```

Start with [docs/explanation/pipeline.md](docs/explanation/pipeline.md) and the [decision records](docs/decisions/index.md). New to Python from R? See [CONTRIBUTING.md](CONTRIBUTING.md#coming-from-r).

## Licence

Code: MIT. Data and outputs: CC BY 4.0, except where a source licence requires otherwise. See the [licence register](docs/data/licences.md).
