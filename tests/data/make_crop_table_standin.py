"""Write ``crop_table_standin.csv``: a made-up crop temperature table for the tests.

It has the real table's crops, MapSPAM codes and number of stages, so code that walks
the crops works on it, and nothing else of the real table: every temperature and
duration below comes from a formula. Run from the repository root:

    uv run python tests/data/make_crop_table_standin.py
"""

import csv
from pathlib import Path

OUT = Path(__file__).with_name("crop_table_standin.csv")
CROPS = (
    ("maize", "maiz", 6),
    ("pearl_millet", "pmil", 6),
    ("sorghum", "sorg", 7),
    ("rice", "rice", 7),
    ("rice_indica", "rice", 5),
    ("common_bean", "bean", 5),
    ("cowpea", "cowp", 5),
    ("groundnut", "grou", 5),
    ("pigeon_pea", "pige", 4),
    ("soybean", "soyb", 4),
    ("bambara_groundnut", "", 4),
    ("cassava", "cass", 6),
    ("potato", "pota", 4),
    ("sweet_potato", "swpo", 6),
    ("yam", "yams", 4),
    ("sunflower", "sunf", 6),
)
NO_DURATIONS = {"rice_indica", "pigeon_pea", "cassava", "sweet_potato"}
OPEN_ENDED = {"cowpea", "yam"}  # the last stage has no longest duration
SHARED = {"maize": (3, 4)}  # stages that share one duration
NO_CEILING = {"cassava": range(1, 7), "pearl_millet": (6,), "sunflower": (4, 5)}
SOIL = {"potato": (1,)}
COLUMNS = (
    "crop",
    "mapspam_code",
    "stage_order",
    "stage",
    "duration_group",
    "duration_min_days",
    "duration_max_days",
    "opt_day_low_c",
    "opt_day_high_c",
    "opt_night_low_c",
    "opt_night_high_c",
    "max_c",
    "max_night_c",
    "min_c",
    "min_night_c",
    "basis",
    "figure",
    "page",
    "note",
)


def rows() -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for crop, code, stages in CROPS:
        group = 0
        for i in range(1, stages + 1):
            shared = SHARED.get(crop)
            if not (shared and i == shared[1]):
                group += 1
            timed = crop not in NO_DURATIONS
            low = 18.25 + i
            out.append(
                {
                    "crop": crop,
                    "mapspam_code": code,
                    "stage_order": i,
                    "stage": f"Stand-in stage {i}",
                    "duration_group": group if timed else "",
                    "duration_min_days": 12 if timed else "",
                    "duration_max_days": ""
                    if not timed or (crop in OPEN_ENDED and i == stages)
                    else 17,
                    "opt_day_low_c": low,
                    "opt_day_high_c": low + 7,
                    "max_c": "" if i in NO_CEILING.get(crop, ()) else low + 16,
                    "min_c": 6.25,
                    "basis": "soil" if i in SOIL.get(crop, ()) else "air",
                    "figure": 1,
                    "page": 1,
                    "note": "Made up for tests; not from any source",
                }
            )
    return out


if __name__ == "__main__":
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows())
