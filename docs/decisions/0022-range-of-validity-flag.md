# 0022 Seasons outside a loss function's range of validity are flagged and kept at low confidence

**Status:** Accepted, 13 Dec 2026. Pete asked for the flag ("add") and approved this design as proposed ("Approve"), both typed in the orchestrator session on 13 Dec 2026. Built as `cc4a_hazards.validity`, called from `cc4a_hazards.probability`. Since 13 Dec 2026 the `seasons` stage writes the flag for the heat sums ([decision 0026](0026-seasons-stage.md)); the drought flag waits for the crop's requirement, in `probability`. The ranges themselves belong to the CC4A evidence tables and are **Pending expert review** there. Since cc4a-evidence commit 4afedcb (15 Dec 2026) groundnut heat has a two-slope form, valid to 600 season degree days; the 170 below is the earlier one-slope limit.

## Context

The loss functions of the CC4A evidence tables (`tables/loss_functions.csv` in the cc4a-evidence repository) turn a season's hazard metric into a yield loss. Some hold only over part of the metric's range. The first to say so is groundnut heat (accepted by Pete on 11 Dec 2026): a log-yield coefficient of 0.0013 per degree day above 30 °C over the season, from the field rate of Schlenker and Lobell (2010), "medium within the range of validity, low beyond it". The range is losses up to about 20 %, about 170 season degree days at the central coefficient. Beyond it a crop model run for the project (CROPGRO-Peanut, 120-day cultivar) loses more than the fixed form gives.

The range was written only in the row's note. The pipeline could not read it, and had no way to mark a season that falls outside it. In the Sahel run, 29.5 % of groundnut crop-area-years are above 170 season degree days (stream B's figure in the row's note), so the flag is not a corner case.

## Decision

1. **The flag compares the row's own metric, in the row's units,** with the range: for groundnut heat, sine degree days above 30 °C summed over the calendar season. It never compares the percentage loss, because the loss depends on which coefficient (low, central or high) is used, while the metric does not.
2. **The evidence table gives the range in four columns** on `loss_functions` rows (not on `hazard_loss` tier rows):

    | Column | Meaning |
    |---|---|
    | `valid_metric_min` | Lowest metric value the function holds for, in the metric's units. Empty: no lower limit stated |
    | `valid_metric_max` | Highest metric value, same units. Empty: no upper limit stated |
    | `valid_cycle_class` | Maturity class the range is for: `all`, or a class name. One row per class where they differ |
    | `valid_basis` | One line on how the limit was set |

    A row with both limits empty states no range. Groundnut heat: maximum 170, class `all`. A limit itself is in the range.
3. **The pipeline reads a snapshot of that table**, `src/cc4a_hazards/data/loss_validity.csv`, made by `scripts/snapshot_loss_validity.py` from one named commit of the evidence repository (read with `git show`, so uncommitted edits are never copied). `loss_validity.json` beside it records the repository, path, commit and checksums; the flag's attributes carry them.
4. **Per crop and hazard the stage writes two variables:**
    - `beyond_valid_range` (`int8`, by year and cell): 0 within, 1 above the maximum, 2 below the minimum, 3 range not stated, −1 no season (a failed start or no data). "Not stated" is kept apart from "within", so that a missing range is never read as the row's own confidence.
    - `share_beyond_valid_range` (`float32`, by cell): the share of seasons with a stated range that fall outside it; missing where none has one.
5. **A flagged season keeps its loss estimate, at low confidence.** It is neither dropped nor clipped to the limit, and the function is not changed beyond the range. This follows the evidence tables' rule that a result takes the lower of the row's and the band's confidence (cc4a-evidence commit b4b988c).
6. **The range is looked up for the loss function the stage applies** (a crop's own row, or `general` where the crop has none); the flag does not choose the row. Where a crop has maturity classes in the calendar, each cell is judged on its class's range, else on the range for all classes.

## Why

- **The row's own words ask for it:** seasons beyond the range "are to be flagged as outside it".
- **A metric range is exact; a loss range is not.** "About 20 % loss" is 170 degree days at the central coefficient but 100 at the high one.
- **A snapshot keeps runs reproducible.** The evidence table changes as streams accept rows; a run must say which version it used, and must not change because someone edited the table.
- **Keeping the estimate** lets maps show the loss with its confidence, instead of leaving holes where the hazard is worst.

## Consequences

- **No map comes out yet.** The flag needs the season sums of the `seasons` stage. The module and its tests are built and checked now.
- **The snapshot is not shipped yet.** It is made once stream B's four columns are committed in cc4a-evidence. Then the table gets a page under `docs/data/` and a row in the licence register (the evidence tables are CC BY 4.0).
- **When groundnut gets maturity classes**, stream B adds one row per class; the short-cycle limit (about 280 to 330 degree days) needs one number chosen first.

## Rerun

```bash
uv run pytest tests/unit/test_validity.py
uv run python scripts/snapshot_loss_validity.py ../cc4a-evidence COMMIT
```

## References

- Schlenker, W. and Lobell, D. B. (2010). Robust negative impacts of climate change on African agriculture. *Environmental Research Letters* 5, 014010. doi:10.1088/1748-9326/5/1/014010 (checked on Crossref, 13 Dec 2026). The field rate of the groundnut heat row, evidence E-0689.
- CC4A evidence tables, `tables/loss_functions.csv`, groundnut heat row, and evidence E-2011 (project crop-model runs, not peer reviewed).
