"""Check the crop temperature table against the text layer of the Concern report.

Usage::

    uv run python scripts/verify_concern_table.py path/to/crop_weather_profiles.pdf

Needs ``pdftotext`` (poppler). The report is not kept in this repository; the URL is in
``docs/data/crop-temperature-thresholds.md``.

For each crop the script reads the figure's page, sorts the temperature labels into one
column per growth stage by their position, and compares the numbers in each column with
the numbers in the table row. It also compares the stage durations. Both directions are
checked: a value in the table that the figure lacks, and a label in the figure that the
table lacks.

What it cannot check is the role of a number (maximum, night maximum, minimum, day or
night optimum), because that is carried by the marker drawn beside the label. Roles were
read from the page images by eye.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from cc4a_hazards.crops import StageProfile, load_temperature_profiles

WORD = re.compile(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)<')
PAGE_HEIGHT = re.compile(r'<page width="[\d.]+" height="([\d.]+)"')
TEMPERATURE = re.compile(r"(\d+(?:\.\d+)?)\s*(?=ºC|-\s*\d)")
ONLY_TEMPERATURES = re.compile(r"[\d.\s\-ºC*]+")
DURATION = re.compile(r"^[\d\s\-≥>]+days")
COLUMN_GAP = 25.0  # points; stage columns are at least 55 apart, labels within one under 15
DURATION_REACH = 20.0  # points a duration label may sit outside its stages' columns


@dataclass
class Label:
    """A run of words on one line of the page, in the figure's own orientation."""

    x0: float
    y: float
    x1: float
    text: str

    @property
    def x(self) -> float:
        """Horizontal centre."""
        return (self.x0 + self.x1) / 2


def read_labels(pdf: Path, page: int) -> list[Label]:
    """Read the words of one page and join neighbours on a line into labels."""
    xml = subprocess.run(
        ["pdftotext", "-f", str(page), "-l", str(page), "-bbox", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    match = PAGE_HEIGHT.search(xml)
    if match is None:
        raise ValueError(f"page {page}: no page size in the text layer")
    height = float(match.group(1))
    words = [
        (float(m[1]), float(m[2]), float(m[3]), float(m[4]), m[5].replace("&gt;", ">"))
        for m in WORD.finditer(xml)
    ]
    long_words = [w for w in words if len(w[4]) >= 4]
    sideways = sum((w[3] - w[1]) > 1.3 * (w[2] - w[0]) for w in long_words)
    if sideways > len(long_words) / 2:  # figure printed sideways: turn the page clockwise
        words = [(height - y1, x0, height - y0, x1, text) for x0, y0, x1, y1, text in words]
    labels: list[Label] = []
    for x0, y0, x1, _, text in sorted(words, key=lambda w: (round(w[1] / 3), w[0])):
        last = labels[-1] if labels else None
        if last is not None and abs(last.y - y0) < 3 and 0 <= x0 - last.x1 < 9:
            last.x1, last.text = x1, f"{last.text} {text}"
        else:
            labels.append(Label(x0, y0, x1, text))
    return labels


def numbers(text: str) -> list[float]:
    """Pull the temperatures out of a label such as ``21.5 ºC - 33 ºC`` or ``24 - 33 ºC``."""
    return sorted(float(n) for n in TEMPERATURE.findall(text))


def expected(stage: StageProfile) -> list[float]:
    """List the temperatures the figure should label for one stage."""
    values = [stage.opt_day_low_c, stage.opt_day_high_c, stage.opt_night_low_c]
    if stage.opt_night_high_c != stage.opt_night_low_c:
        values.append(stage.opt_night_high_c)
    values += [stage.max_c, stage.max_night_c, stage.min_c, stage.min_night_c]
    return sorted(v for v in values if v is not None)


def check_crop(crop: str, stages: tuple[StageProfile, ...], labels: list[Label]) -> list[str]:
    """Compare one crop's rows with the labels of its figure and return the problems."""
    problems: list[str] = []
    temps = sorted(
        (lab for lab in labels if "ºC" in lab.text and ONLY_TEMPERATURES.fullmatch(lab.text)),
        key=lambda lab: lab.x,
    )
    columns: list[list[Label]] = []
    for lab in temps:
        if columns and lab.x - columns[-1][-1].x < COLUMN_GAP:
            columns[-1].append(lab)
        else:
            columns.append([lab])
    if len(columns) != len(stages):
        return [f"{crop}: figure has {len(columns)} label columns, table has {len(stages)} stages"]
    centres = [sum(lab.x for lab in col) / len(col) for col in columns]
    for stage, column in zip(stages, columns, strict=True):
        found = sorted(n for lab in column for n in numbers(lab.text))
        if found != expected(stage):
            problems.append(
                f"{crop} stage {stage.stage_order} ({stage.stage}): "
                f"figure {found}, table {expected(stage)}"
            )

    # The table holds dry-bean durations; the green-bean ones are kept in the row's note.
    durations = [lab for lab in labels if DURATION.match(lab.text) and "(green)" not in lab.text]
    groups: dict[int, list[StageProfile]] = {}
    for stage in stages:
        if stage.duration_group is not None:
            groups.setdefault(stage.duration_group, []).append(stage)
    used: set[int] = set()
    for group, members in groups.items():
        low = centres[members[0].stage_order - 1] - DURATION_REACH
        high = centres[members[-1].stage_order - 1] + DURATION_REACH
        lower, upper = members[0].duration_min_days, members[0].duration_max_days
        wanted = [lower] if upper in (None, lower) else [lower, upper]
        hits = [
            i
            for i, lab in enumerate(durations)
            if low <= lab.x <= high and [int(n) for n in re.findall(r"\d+", lab.text)] == wanted
        ]
        if hits:
            used.update(hits)
        else:
            problems.append(f"{crop} duration group {group}: no label reads {wanted} days")
    spare = [lab.text for i, lab in enumerate(durations) if i not in used]
    if spare:
        problems.append(f"{crop}: duration labels not in the table: {spare}")
    return problems


def main(pdf: Path) -> int:
    """Check every crop and print a line for each; return the number of problems."""
    count = 0
    for crop, stages in load_temperature_profiles().items():
        problems = check_crop(crop, stages, read_labels(pdf, stages[0].page))
        count += len(problems)
        status = "ok" if not problems else "DIFFERS"
        print(f"{crop:<18} figure {stages[0].figure:>2} page {stages[0].page:>2}  {status}")
        for problem in problems:
            print(f"    {problem}")
    print(f"{count} problem(s)")
    return count


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(1 if main(Path(sys.argv[1])) else 0)
