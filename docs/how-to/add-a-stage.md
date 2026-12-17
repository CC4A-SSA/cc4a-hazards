# Add a stage

A stage is a function that fills a directory. Everything around it (where the directory is, whether the work is already done, safe completion, the provenance record, the command) is shared. See [decision 0008](../decisions/0008-stage-outputs.md).

1. **Write the logic as functions** in a module under `src/cc4a_hazards/`. They take arrays and settings and return arrays. They do not read environment variables or build paths. `reduce_year` in `dekad_cube.py` is an example.
2. **Test them** in `tests/unit/` with small synthetic arrays. A test should run in under a second and must not use the network. `tests/synthetic.py` writes small source stores laid out like the real ones.
3. **Write the builder**: a function `build(cfg, inputs, out)` in the same module.
    - `cfg` is the run settings.
    - `inputs` maps the name of each stage this one reads to its finished output directory.
    - `out` is an empty directory to fill.
    - It returns a dictionary of what it wants recorded about the output: sizes, counts, check results.
    - If the data cannot be trusted it raises `CheckFailedError`. Nothing is then kept.
4. **Declare the stage** in `STAGES` in `src/cc4a_hazards/stages.py`:
    - `settings`: the run settings the output depends on, and no others;
    - `sources`: the daily sources it reads, if any;
    - `needs`: the stages it reads;
    - `builder`: where the function is, as `module:function`.

    The command, the skip rule and the provenance record follow from this. There is nothing to add to `cli.py`.
5. **Raise `version`** on the stage whenever a later code change would alter its output for the same settings. Otherwise finished outputs are not rebuilt.
6. **Add dependencies with uv**, for example `uv add pyarrow`. Commit `pyproject.toml` and `uv.lock` together.
7. **Document it**: a docstring on every public function, a page or section under `docs/data/` for what the output holds, a line in `CHANGELOG.md`, and a decision record if the design changed.
8. **Run `make check` and `make docs`** before opening a pull request.
