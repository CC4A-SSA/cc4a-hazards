# First run

This takes about five minutes and needs no data.

## 1. Install

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then from the repository:

```bash
uv sync
```

uv creates `.venv/` with the Python version and packages recorded in `uv.lock`. Every machine gets the same versions.

## 2. Look at a run

A run is described by one settings file. `runs/kenya-smoke.yaml` is a small test run.

```bash
uv run cc4a-hazards info runs/kenya-smoke.yaml
```

This validates the file and prints the grid, the pinned sources, a hash of the settings file and the key of each built stage. A stage's key changes only when a setting that stage uses changes.

## 3. List the stages

```bash
uv run cc4a-hazards stages
```

Each stage is also a command, for example `uv run cc4a-hazards dekads runs/kenya-smoke.yaml`. Until a stage is built, its command says so and exits with status 3.

## 4. Run the checks

```bash
make check
```

This lints, type-checks and tests the code, the same as CI.

## Next

[Build a Kenya cube](kenya-cube.md) from real data and read it.
