import csv
from pathlib import Path

import pytest
from pydantic import ValidationError

from cc4a_hazards import crops
from cc4a_hazards.crops import (
    REPRODUCTIVE_STAGES,
    TABLE_ENV,
    WHOLE_SEASON,
    HeatThresholds,
    HeatWindow,
    StageProfile,
    StageWindow,
    heat_thresholds,
    heat_window,
    load_temperature_profiles,
    stage_windows,
    stages_of,
    window_thresholds,
)


def _row(**changes: object) -> dict[str, object]:
    row: dict[str, object] = {
        "crop": "maize",
        "mapspam_code": "maiz",
        "stage_order": 1,
        "stage": "Germination and emergence",
        "duration_group": 1,
        "duration_min_days": 15,
        "duration_max_days": 25,
        "opt_day_low_c": 26,
        "opt_day_high_c": 31,
        "max_c": 40,
        "min_c": 10,
        "basis": "air",
        "figure": 1,
        "page": 10,
    }
    row.update(changes)
    return {key: value for key, value in row.items() if value is not None}


@pytest.mark.crop_table
def test_table_has_every_crop_and_stage() -> None:
    table = load_temperature_profiles()
    assert len(table) == 16
    assert sum(len(stages) for stages in table.values()) == 84
    assert {s.basis for stages in table.values() for s in stages} == {"air", "soil"}


@pytest.mark.crop_table
def test_only_bambara_groundnut_lacks_a_mapspam_code() -> None:
    table = load_temperature_profiles()
    assert [crop for crop, stages in table.items() if stages[0].mapspam_code is None] == [
        "bambara_groundnut"
    ]


@pytest.mark.crop_table
def test_maize_tasselling_and_flowering_are_not_swapped() -> None:
    # The earlier workbook dropped the tasselling box and shifted the rows after it.
    tasselling, flowering = stages_of("maize")[2:4]
    assert (tasselling.opt_day_low_c, tasselling.opt_day_high_c, tasselling.max_c) == (19, 30, 39)
    assert (flowering.opt_day_low_c, flowering.opt_day_high_c, flowering.max_c) == (28, 33, 37)
    assert tasselling.duration_group == flowering.duration_group


@pytest.mark.crop_table
def test_values_the_figure_leaves_blank_stay_blank() -> None:
    assert all(stage.max_c is None for stage in stages_of("cassava"))
    assert [stage.max_c for stage in stages_of("pearl_millet")] == [45, 49, None, None, 43, None]


@pytest.mark.crop_table
def test_unknown_crop_lists_the_known_ones() -> None:
    with pytest.raises(KeyError, match="known crops: maize, pearl_millet"):
        stages_of("teff")


@pytest.mark.crop_table
def test_maize_stage_windows_add_up() -> None:
    windows = stage_windows("maize")
    assert windows is not None
    assert windows[0] == StageWindow(1, 0, 0, 15, 25)
    assert windows[2] == StageWindow(3, 40, 65, 55, 85)
    assert windows[3] == StageWindow(4, 40, 65, 55, 85)  # shares one duration with tasselling
    assert windows[5] == StageWindow(6, 90, 130, 100, 145)


@pytest.mark.crop_table
def test_open_ended_last_stage_has_no_latest_end() -> None:
    windows = stage_windows("yam")
    assert windows is not None
    assert windows[-1] == StageWindow(4, 50, 65, 85, None)


@pytest.mark.crop_table
def test_crop_without_durations_has_no_windows() -> None:
    assert stage_windows("cassava") is None


@pytest.mark.crop_table
def test_heat_thresholds_follow_the_temperature_bands() -> None:
    flowering = stages_of("maize")[3]
    assert heat_thresholds(flowering) == HeatThresholds(33, 35, 37)
    assert heat_thresholds(flowering, severe_fraction=0.25) == HeatThresholds(33, 34, 37)


@pytest.mark.crop_table
def test_heat_thresholds_without_a_ceiling_stop_at_moderate() -> None:
    assert heat_thresholds(stages_of("cassava")[0]) == HeatThresholds(30, None, None)


@pytest.mark.crop_table
def test_soil_temperatures_give_no_heat_thresholds() -> None:
    sprouting, early_vegetative = stages_of("potato")[:2]
    assert heat_thresholds(sprouting) is None
    assert heat_thresholds(early_vegetative) == HeatThresholds(27, 32, 37)


@pytest.mark.crop_table
def test_severe_fraction_must_be_a_fraction() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        heat_thresholds(stages_of("maize")[0], severe_fraction=1.5)
    with pytest.raises(ValueError, match="between 0 and 1"):
        window_thresholds("maize", severe_fraction=-0.1)


@pytest.mark.crop_table
def test_every_crop_has_exactly_one_heat_window() -> None:
    table = load_temperature_profiles()
    assert not set(REPRODUCTIVE_STAGES) & WHOLE_SEASON
    assert set(REPRODUCTIVE_STAGES) | WHOLE_SEASON == set(table)
    for crop, (first, last) in REPRODUCTIVE_STAGES.items():
        assert 1 < first <= last <= len(table[crop]), crop


@pytest.mark.crop_table
def test_no_heat_window_splits_a_shared_duration() -> None:
    for crop, stages in load_temperature_profiles().items():
        window = heat_window(crop)
        groups = [None, *(s.duration_group for s in stages), None]
        if stages[0].duration_group is not None:
            assert groups[window.first_stage - 1] != groups[window.first_stage], crop
            assert groups[window.last_stage] != groups[window.last_stage + 1], crop


@pytest.mark.crop_table
def test_maize_window_runs_from_tasselling_to_kernel_development() -> None:
    assert heat_window("maize") == HeatWindow("maize", "reproductive", 3, 5, 40, 65, 50, 65)
    assert [s.stage for s in stages_of("maize")[2:5]] == [
        "Tasselling",
        "Flowering, anthesis",
        "Kernel development",
    ]


@pytest.mark.crop_table
def test_root_and_tuber_crops_are_judged_over_the_whole_season() -> None:
    assert heat_window("yam") == HeatWindow("yam", "season", 1, 4, 0, 0, 85, None)
    assert heat_window("cassava") == HeatWindow("cassava", "season", 1, 6, None, None, None, None)


@pytest.mark.crop_table
def test_open_ended_reproductive_window_has_no_longest_length() -> None:
    assert heat_window("cowpea") == HeatWindow("cowpea", "reproductive", 4, 5, 35, 45, 35, None)


@pytest.mark.crop_table
def test_crop_without_a_heat_window_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(crops, "WHOLE_SEASON", frozenset())
    with pytest.raises(ValueError, match="no heat window assigned"):
        heat_window("cassava")
    with pytest.raises(KeyError, match="unknown crop"):
        heat_window("teff")


@pytest.mark.crop_table
def test_window_thresholds_take_the_lowest_value_in_the_window() -> None:
    # Maize: optimum upper ends 30, 33, 30 and ceilings 39, 37, 36 across the three stages.
    assert window_thresholds("maize") == HeatThresholds(30, 33, 36)
    assert window_thresholds("maize", severe_fraction=0.25) == HeatThresholds(30, 31.5, 36)
    # Sorghum keeps the flowering ceiling of 37, not the 40 of the stage after it.
    assert window_thresholds("sorghum") == HeatThresholds(28, 32.5, 37)


@pytest.mark.crop_table
def test_window_thresholds_use_a_ceiling_from_any_stage_that_has_one() -> None:
    # Pearl millet: grain filling has no ceiling, flowering has 43.
    assert window_thresholds("pearl_millet") == HeatThresholds(29, 36, 43)
    assert window_thresholds("sunflower") == HeatThresholds(25, None, None)
    assert window_thresholds("cassava") == HeatThresholds(27, None, None)


@pytest.mark.crop_table
def test_window_thresholds_leave_out_soil_temperature_stages() -> None:
    # Potato: only early vegetative growth is an air temperature.
    assert window_thresholds("potato") == HeatThresholds(27, 32, 37)
    soil_only = tuple(s for s in stages_of("potato") if s.basis == "soil")
    assert crops._bands(soil_only, 0.5) is None


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"opt_day_low_c": 32}, "optimum day range is reversed"),
        ({"opt_night_low_c": 20}, "both ends or neither"),
        ({"opt_night_low_c": 25, "opt_night_high_c": 20}, "optimum night range is reversed"),
        ({"max_c": 30}, "maximum is below"),
        ({"min_c": 27}, "minimum is above"),
        ({"duration_group": None}, "needs a duration group"),
        ({"duration_max_days": 10}, "duration range is reversed"),
        ({"basis": "leaf"}, "basis"),
        ({"mapspam_code": "maize"}, "mapspam_code"),
    ],
)
def test_inconsistent_rows_are_rejected(changes: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        StageProfile.model_validate(_row(**changes))


def _stages(*rows: dict[str, object]) -> tuple[StageProfile, ...]:
    return tuple(StageProfile.model_validate(row) for row in rows)


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ((_row(), _row(stage_order=3, duration_group=2)), "without gaps"),
        ((_row(), _row(stage_order=2, duration_group=2, page=11)), "same on every row"),
        (
            (
                _row(),
                _row(
                    stage_order=2,
                    duration_group=None,
                    duration_min_days=None,
                    duration_max_days=None,
                ),
            ),
            "every stage or for none",
        ),
        ((_row(), _row(stage_order=2, duration_group=3)), "in stage order"),
        ((_row(), _row(stage_order=2, duration_max_days=30)), "share one duration"),
        (
            (_row(duration_max_days=None), _row(stage_order=2, duration_group=2)),
            "only the last duration",
        ),
    ],
)
def test_inconsistent_crops_are_rejected(rows: tuple[dict[str, object], ...], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        crops._check_crop("maize", _stages(*rows))


@pytest.mark.crop_table
def test_table_has_no_stray_whitespace_or_unknown_columns() -> None:
    with crops.table_path().open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        assert set(reader.fieldnames) == set(StageProfile.model_fields)
        for row in reader:
            assert all(value == value.strip() for value in row.values())


def test_a_missing_table_says_where_to_get_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(TABLE_ENV, str(tmp_path / "absent.csv"))
    load_temperature_profiles.cache_clear()
    try:
        with pytest.raises(FileNotFoundError, match="not in this repository"):
            load_temperature_profiles()
    finally:
        load_temperature_profiles.cache_clear()


def test_a_table_other_than_the_checked_one_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other.csv"
    other.write_text(",".join(StageProfile.model_fields) + "\n", encoding="utf-8")
    monkeypatch.setenv(TABLE_ENV, str(other))
    load_temperature_profiles.cache_clear()
    try:
        with pytest.raises(ValueError, match="is not the checked table"):
            load_temperature_profiles()
    finally:
        load_temperature_profiles.cache_clear()


def test_without_the_variable_the_table_is_read_from_the_data_root(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(TABLE_ENV, raising=False)
    assert crops.table_path() == data_dir / "reference" / crops.TABLE
