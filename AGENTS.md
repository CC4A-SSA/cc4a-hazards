# Instructions for coding agents

Read `CONTRIBUTING.md` first. Its rules apply to you. This file adds what an agent most often gets wrong.

## Commands

```bash
uv sync --group docs     # install
make check               # lint, types, tests, hygiene: run before every commit
make docs                # build the docs, failing on warnings
make format              # fix formatting
```

Run tools through `uv run` or `make`. Do not call a system Python, pip or conda.

## Hard rules

- **This repository is public.** Never write internal IP addresses, internal host names, mount identifiers or credentials, in code, docs, commit messages or pasted output. Not even to recommend removing them. `scripts/check_hygiene.sh` checks for the common cases; it does not replace reading what you paste.
- **No data in git**, including small samples of third-party data. Tests build synthetic arrays. The one exception is a small table of parameters the code needs, such as crop thresholds: it goes in `src/cc4a_hazards/data/`, with a page under `docs/data/` giving its source and a row in the licence register, and only if its licence allows publishing it. A table whose terms do not (such as the Concern crop table) is read from the data root and pinned by SHA-256 in code.
- **Do not push, publish, open a pull request or upload data** unless the person you work for asked for that step. On the maintainer's machine only the `public` line may be pushed, by the routine in [update the public repository](docs/how-to/update-the-public-repository.md); `main` there holds history that may not be published.
- **Commit only files you changed for the task.** Leave other people's work alone.
- **Do not weaken a check to get it to pass.** No blanket `# type: ignore`, `# noqa`, skipped tests or loosened tolerances. If a check is wrong, say so and stop.

## Working method

- A new behaviour comes with a test that fails without it.
- Report what you ran and what it printed. If you did not run something, say that.
- Numbers quoted in docs must come from a command a reader can rerun.
- Design changes get a record in `docs/decisions/`. Do not edit an accepted record; add one that supersedes it.
- Pipeline stages must be safe to rerun. `cc4a_hazards.runner.execute` does this for a stage declared in `stages.py`: it skips an output whose stage key matches and builds under a temporary name. Declare every setting a stage uses, and raise its `version` when a code change alters its output.
- Tests do not use the network. Build sources with `tests/synthetic.py`.
