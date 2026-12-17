# Command line

```text
cc4a-hazards [--version] [--verbose] COMMAND [RUN_FILE] [--force]
```

| Command | Does | Built |
|---|---|---|
| `info` | Validate a run settings file and print what it describes, with the key of each built stage | yes |
| `stages` | List the stages in run order (takes no run file) | yes |
| `crops` | List the crops with temperature thresholds and what each supports (takes no run file) | yes |
| `heat-windows` | List each crop's heat window and the thresholds of its three heat tiers (takes no run file) | yes |
| `acquire` | Copy the pinned daily cubes for the run's box and years, and check them | yes |
| `acquire-tmin` | Copy the pinned daily minimum temperature for the run's box and years, and check it | yes |
| `tmax-offset` | Estimate the offset of the temperature source in every cell, from station offsets | yes |
| `dekads` | Reduce daily rainfall and temperature to ten-day sums, counts and degree days | yes |
| `onset` | Find each cell's rainy seasons and their onset and cessation in every year | yes |
| `calendar` | Build the season calendar: start, length, seasons and weights per cell | yes |
| `seasons` | Sum the dekadal cube over each season window | phase 3 |
| `probability` | Classify seasons by severity and combine seasons by weight | phase 3 |
| `exposure` | Multiply hazard probability by crop production | phase 4 |
| `admin` | Total the results by administrative unit | phase 4 |
| `publish` | Run release checks, record versions and upload | phase 5 |

## Options

| Option | Where | Does |
|---|---|---|
| `--verbose`, `-v` | before the command | Reports progress while a stage runs |
| `--force` | after a stage command | Rebuilds the stage even if its output is already there |
| `--version` | alone | Prints the version |

## What a stage prints

One line on standard output: `built` or `up to date`, then the output directory.

```text
built  /data/kenya/dekads/3f0c1d2e4b5a6978
```

Progress and errors go to standard error. See [stage outputs](outputs.md) for what is in the directory.

## Exit status

| Status | Meaning |
|---|---|
| 0 | Built, or already up to date |
| 1 | The run settings are invalid, a stage it reads has not been run, or `CC4A_HAZARDS_DATA` is not set |
| 2 | Wrong usage |
| 3 | The stage is not built yet |
| 4 | The data failed a check. Nothing was written |
