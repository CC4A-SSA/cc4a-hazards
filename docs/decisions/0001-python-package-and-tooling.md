# 0001 Python package and tooling

**Status:** Proposed, 20 Nov 2026.

## Context

The earlier hazard pipeline is a set of numbered R scripts with Python, C++ and shell around them. Nothing is importable, so little is unit-tested, and there are no automated checks on a change. CC4A needs a pipeline that others can install, read and trust.

## Decision

Build one installable Python package.

| Concern | Choice |
|---|---|
| Environment | uv, with a committed lockfile |
| Packaging | `pyproject.toml`, `src/` layout |
| Settings | One YAML file per run, validated with pydantic. Machine paths come from the environment |
| Command line | typer, one command per stage |
| Tests | pytest and hypothesis, on small synthetic data |
| Style and types | ruff and mypy (strict) |
| CI | GitHub Actions: lint, types, tests, hygiene, docs build |
| Docs | MkDocs Material and mkdocstrings, NumPy-style docstrings |
| Arrays (from phase 1) | xarray, zarr, dask; numba for fast kernels |
| Tables (from phase 4) | pyarrow, duckdb |

Dependencies are added in the phase that first imports them, so the lockfile only holds what the code uses.

No workflow engine. Stages are commands that skip finished work. Revisit if the stage graph grows.

## Consequences

- One command installs the same environment everywhere.
- A change that breaks a test or a type cannot be merged.
- The team mostly writes R, so the contributor guide carries an R-to-Python map.
- The docs tool will change. Material for MkDocs reaches end of life on 5 May 2027 (its own build notice, seen 20 Nov 2026). Its successor Zensical reads the same `mkdocs.yml`; Quarto is the other option. Choose before the first release.
