# Test data

`crop_table_standin.csv` is a **made-up** crop temperature table. Tests read it in place of the Concern Worldwide (2017) table, which may not be published and is not in this repository.

- **Taken from the real table:** the crop names and the number of stages per crop, so code that walks the crops and their windows works on it.
- **Taken from MapSPAM:** the MapSPAM codes.
- **Made up:** every stage name, temperature and duration. They come from a formula in `make_crop_table_standin.py`:
  - stage *i* has an optimum from 18.25 + *i* to 25.25 + *i* °C, a ceiling at 34.25 + *i* °C and a floor at 6.25 °C;
  - each stage lasts 12 to 17 days;
  - a few crops lack durations or ceilings, or have an open-ended last stage or a soil-temperature stage, so those cases are tested.

None of its numbers are from the report. The formula was checked against the report so that no cell equals the report's value for the same crop, stage and column (shifted 19 Dec 2026; the first version matched four cells by chance). Do not use it for anything but tests.

Remake it with:

```bash
uv run python tests/data/make_crop_table_standin.py
```

Tests marked `crop_table` read the real table and are skipped without it (see `docs/data/crop-temperature-thresholds.md`).
