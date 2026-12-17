# Run settings

One YAML file per run, in `runs/`. Unknown keys are rejected.

| Key | Type | Meaning |
|---|---|---|
| `name` | text | Lower-case letters, digits and hyphens. Used in output paths |
| `bbox` | `west`, `south`, `east`, `north` | Bounding box in degrees. Snapped outward to the source lattice |
| `resolution_deg` | number | Working cell size. Default 0.05 |
| `first_year`, `last_year` | whole numbers | Years of daily data to use, both included. 1981 or later. Each must be complete in every source |
| `sources` | `rainfall`, `tmax` and `tmin` | The daily sources, see below. `tmin` may be left out, but `acquire-tmin` and `dekads` then cannot run |
| `heat_thresholds_c` | list of numbers | Temperature ladder for hot-day counts, in °C. Strictly increasing, each a multiple of 0.1 |
| `degree_day_bases_c` | list of numbers | Base temperatures for degree days, in °C ([decision 0015](../decisions/0015-degree-days.md)). Strictly increasing, each a multiple of 0.1, from 0 to 50. Left out: no degree days |
| `tmax_correction` | `stations`, `sha256`, `first_year`, `last_year` | The correction of the temperature source, see below. Left out: no correction |
| `tmax_offset_shift_se` | number, −3 to 3 | Moves the offset by that many of each cell's standard errors before `dekads` subtracts it, for a sensitivity run. Default 0 |

Each source has four keys:

| Key | Meaning |
|---|---|
| `url` | The dataset's page on the Hugging Face Hub. A local directory also works, for a copy on disk |
| `revision` | The full 40-character commit hash of the dataset. A branch or tag name is rejected |
| `store` | Path of the Zarr store inside the dataset |
| `variable` | Name of the array to read |

`tmax_correction` ([decision 0010](../decisions/0010-correcting-the-temperature-level.md)):

| Key | Meaning |
|---|---|
| `stations` | File name of the station table, in `inputs/` under the data root. Made by `scripts/station_covariates.py`. Not kept in git |
| `sha256` | SHA-256 of that file. A table that does not match is refused |
| `first_year`, `last_year` | Years over which the values describing a cell are worked out. Default 2015 and 2024. Must be the years the table was made with, and lie within the run's years |

Which settings rebuild which stage:

| Setting changed | `acquire` | `acquire-tmin` | `tmax-offset` | `dekads` |
|---|---|---|---|---|
| `name` | new directory, same key | new directory, same key | new directory, same key | new directory, same key |
| `bbox`, `resolution_deg`, `first_year`, `last_year` | rebuilt | rebuilt | rebuilt | rebuilt |
| `rainfall` or `tmax`: `url`, `revision`, `store` or `variable` | rebuilt | rebuilt | rebuilt if it is `tmax` | rebuilt |
| `tmin`: `url`, `revision`, `store` or `variable` | untouched | rebuilt | untouched | rebuilt |
| `heat_thresholds_c`, `degree_day_bases_c` | untouched | untouched | untouched | rebuilt |
| `tmax_correction` | untouched | untouched | rebuilt | rebuilt |
| `tmax_offset_shift_se` | untouched | untouched | untouched | rebuilt |

Machine paths are not settings. See [Set up a machine](../how-to/set-up-a-machine.md).

## The run files in this repository

| File | Box | Years | For |
|---|---|---|---|
| `runs/kenya-smoke.yaml` | Kenya | 2021 to 2023 | A quick test on any machine |
| `runs/kenya.yaml` | Kenya | 1981 to 2025 | Testing thresholds and day rules before the Africa run |
| `runs/sahel.yaml` | 17.6° W to 24° E, 7.4 to 17° N | 1981 to 2025 | Testing the heat tiers of pearl millet and sorghum where both are grown widely |
| `runs/sahel-se-plus.yaml`, `runs/sahel-se-minus.yaml` | as `sahel` | 1981 to 2025 | The same with the offset moved by one standard error either way; same run name, so only the dekadal cube is rebuilt |
| `runs/east-africa-smoke.yaml` | 29 to 46° E, 6° S to 12° N | 2021 to 2023 | A scale test: a box that spans several source chunks |

::: cc4a_hazards.config.RunConfig
    options:
      show_root_heading: false
      members: [grid, heat_thresholds_tenths, settings_hash]
