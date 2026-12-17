# Contributing

## Set up

```bash
uv sync --group docs
uv run pre-commit install
```

## Before a pull request

```bash
make format
make check
make docs
```

CI runs the same checks. A pull request merges only when they pass.

## Rules

1. **Logic lives in functions with tests.** Commands in `cli.py` only load settings, call functions and write outputs.
2. **No machine paths, host names or credentials in code or docs.** Paths come from `CC4A_HAZARDS_DATA`. The repository is public.
3. **No data in git.** Small parameter tables the code needs (crop thresholds, for example) are the exception: they live in `src/cc4a_hazards/data/`, each with a source page under `docs/data/` and a row in the licence register.
4. **Every public function has a NumPy-style docstring** that states units.
5. **Units are checked at every conversion**, in code, not only in comments.
6. **Missing data stays missing.** An incomplete season is not a partial season.
7. **Every stage output ends with a provenance record**, written for you by `cc4a_hazards.runner.execute`. See `docs/how-to/add-a-stage.md`.
8. **A design change gets a decision record** in `docs/decisions/`.
9. **Add dependencies with `uv add`** and commit `pyproject.toml` with `uv.lock`.
10. **Note user-visible changes in `CHANGELOG.md`.**

## Coming from R

| In R | Here |
|---|---|
| `renv` | `uv` (`uv sync`, `uv add`, `uv.lock`) |
| `Rscript script.R` | `uv run cc4a-hazards <stage> runs/<run>.yaml` |
| `testthat` | `pytest` (`make test`) |
| `roxygen2` comments | docstrings, rendered by mkdocstrings |
| `styler`, `lintr` | `ruff format`, `ruff check` |
| `terra::rast` stacks | `xarray` datasets with named dimensions |
| `data.table` on Parquet | `duckdb` or `pyarrow` |
| `Rcpp` kernels | `numba` functions |
| `stopifnot()` | `assert` in tests; raise a clear error in package code |

Type hints are checked by `mypy`. They are worth the effort: they catch a wrong argument before the code runs on a server for an hour.
