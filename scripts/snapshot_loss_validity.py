r"""Copy the ranges of validity of the CC4A loss functions into the package.

Usage::

    uv run python scripts/snapshot_loss_validity.py EVIDENCE_CHECKOUT COMMIT

Reads ``tables/loss_functions.csv`` at ``COMMIT`` of a local checkout of the cc4a-evidence
repository (with ``git show``, so the working tree's own changes are never copied), checks
it, and writes ``src/cc4a_hazards/data/loss_validity.csv`` with the columns the pipeline
keeps, and ``loss_validity.json`` with the commit and checksums (decision 0022). It uses
no network.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from cc4a_hazards import validity

REPOSITORY = "https://github.com/CC4A-SSA/evidence"
OUT_DIR = Path(__file__).resolve().parents[1] / "src" / "cc4a_hazards" / "data"


def main(checkout: Path, commit: str) -> None:
    full = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "--verify", f"{commit}^{{commit}}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    text = subprocess.run(
        ["git", "-C", str(checkout), "show", f"{full}:{validity.EVIDENCE_PATH}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    table = validity.write_snapshot(text, OUT_DIR, repository=REPOSITORY, commit=full)
    ranges = validity.parse_table(text)
    stated = [r for r in ranges if r.stated]
    print(f"{table}: {len(ranges)} rows, {len(stated)} with a range, from commit {full}")
    for r in stated:
        print(f"  {r.commodity} {r.hazard} {r.cycle_class}: {r.low} to {r.high}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2])
