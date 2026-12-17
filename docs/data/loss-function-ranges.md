# Loss-function ranges of validity

The flag for seasons outside a loss function's range of validity ([decision 0022](../decisions/0022-range-of-validity-flag.md)) and the `seasons` stage ([decision 0026](../decisions/0026-seasons-stage.md)) read the ranges and the hazard windows from one table shipped with the package:

`src/cc4a_hazards/data/loss_validity.csv`

with its source recorded beside it in `src/cc4a_hazards/data/loss_validity.json`.

## Source

The CC4A evidence tables: `tables/loss_functions.csv` in the cc4a-evidence repository (<https://github.com/CC4A-SSA/evidence>), at commit [`da8aae5f7857d9be9e948f2e95c39bc3dee851d2`](https://github.com/CC4A-SSA/evidence/commit/da8aae5f7857d9be9e948f2e95c39bc3dee851d2) (17 Dec 2026; on GitHub once cc4a-evidence is pushed). The values are those of the evidence tables, not of this pipeline, and are **Pending expert review** there. This copy changes only when the snapshot is remade from a newer commit.

## What the table holds

One row per loss function of the evidence table, with the columns the pipeline needs and none of the notes or parameters. Rows without a range are kept, so that a function with no stated range is told apart from one the table does not have.

| Column | Meaning |
|---|---|
| `commodity`, `hazard` | The loss function's row in the evidence table |
| `form`, `metric`, `metric_base_c` | The function's form, its metric and the metric's base temperature, for reading the range |
| `confidence`, `status` | The row's own confidence and status |
| `valid_metric_min`, `valid_metric_max` | The range of validity in the metric's own units. Empty: no limit stated on that side |
| `valid_cycle_class` | Maturity class the range is for: `all`, or a class name. Empty only where no limit is stated |
| `valid_basis` | How the limit was set |
| `window_start_frac`, `window_end_frac` | The window the row's metric is summed over, as fractions of the calendar's cycle counted from sowing. Empty: the calendar's heat window for heat rows, the whole cycle for drought rows |
| `window_start_days`, `window_length_days` | Or a window in whole days from sowing, always cut at the end of the cycle ([decision 0031](../decisions/0031-heat-window-capped-at-cycle.md)). A row gives shares or days, never both |

At the commit above the table has 94 rows. Three state a range, all heat above 30 °C for all classes: groundnut up to 600 season degree days, with its two-slope form (`exp_dd_two_slope`, break at 300); maize up to 120; sugarcane up to 2,200. Five give a window in cycle shares: sorghum and pigeon pea heat 0.5 to 0.9 of the cycle; groundnut, pearl millet and sugarcane heat 0 to 1, the whole cycle. Six give a window in days: maize, wheat, barley, small millets, other cereals and the general row, heat from sowing to 150 days after, cut at the cycle end.

## Remaking it

```bash
uv run python scripts/snapshot_loss_validity.py PATH/TO/cc4a-evidence COMMIT
```

The script reads the table at `COMMIT` with `git show`, so it never copies uncommitted edits and uses no network. It checks the table, rewrites both files and prints the rows that state a range. The JSON file records the repository, path, full commit, the checksum of the source table and of the snapshot, and when it was made.

## Licence

The evidence tables are CC BY 4.0 (cc4a-evidence README). See the [licence register](licences.md).
