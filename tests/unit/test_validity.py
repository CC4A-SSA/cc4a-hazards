import json
from pathlib import Path

import numpy as np
import pytest

from cc4a_hazards import probability, validity
from cc4a_hazards.validity import (
    ABOVE,
    ALL_CLASSES,
    BELOW,
    NO_SEASON,
    NOT_STATED,
    WITHIN,
    ValidRange,
)

HEADER = (
    "commodity,hazard,form,metric,metric_base_c,param_central,confidence,status,"
    "valid_metric_min,valid_metric_max,valid_cycle_class,valid_basis,note\n"
)
GROUNDNUT = (
    'groundnut,heat,exp_dd,"season degree days above 30 C",30,0.0013,medium,'
    'Pending expert review,,170,all,"about 20 % loss at central k","long, quoted, note"\n'
)


def table_text(*rows: str) -> str:
    return HEADER + "".join(rows)


def test_a_stated_range_is_read_in_the_metric_units() -> None:
    (row,) = validity.parse_table(table_text(GROUNDNUT))
    assert row == ValidRange(
        "groundnut", "heat", "all", None, 170.0, "about 20 % loss at central k"
    )
    assert row.stated


def test_a_row_without_limits_states_no_range_and_counts_for_all_classes() -> None:
    (row,) = validity.parse_table(table_text("maize,heat,exp_dd,m,30,0.01,low,accepted,,,,\n"))
    assert row.cycle_class == ALL_CLASSES
    assert not row.stated


@pytest.mark.parametrize(
    ("limits", "message"),
    [
        ("200,170,all", "above valid_metric_max"),
        ("x,170,all", "not a number"),
        ("0,inf,all", "not a finite number"),
        (",170,", "needs valid_cycle_class"),
    ],
)
def test_a_bad_range_is_refused(limits: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        validity.parse_table(table_text(f"groundnut,heat,f,m,30,1,low,s,{limits},b,\n"))


def test_the_same_function_and_class_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="appears twice"):
        validity.parse_table(table_text(GROUNDNUT, GROUNDNUT))


def test_a_table_without_the_range_columns_is_refused() -> None:
    with pytest.raises(ValueError, match="valid_metric_min"):
        validity.parse_table("commodity,hazard\ngroundnut,heat\n")


def test_a_class_uses_its_own_range_then_the_one_for_all_classes() -> None:
    table = validity.parse_table(
        table_text(GROUNDNUT, "groundnut,heat,f,m,30,1,low,s,,300,short,b,\n")
    )
    short = validity.range_for(table, "groundnut", "heat", "short")
    long = validity.range_for(table, "groundnut", "heat", "long")
    assert short is not None
    assert long is not None
    assert (short.high, long.high) == (300.0, 170.0)
    assert validity.range_for(table, "groundnut", "drought") is None


def test_seasons_are_flagged_against_both_limits_and_a_limit_is_within() -> None:
    valid = ValidRange("c", "h", ALL_CLASSES, 10.0, 170.0, "")
    metric = np.array([5.0, 10.0, 100.0, 170.0, 170.5, np.nan, 50.0])
    held = np.array([True, True, True, True, True, True, False])
    flags = validity.flag(metric, held, valid)
    assert flags.dtype == np.int8
    assert flags.tolist() == [BELOW, WITHIN, WITHIN, WITHIN, ABOVE, NO_SEASON, NO_SEASON]


def test_no_range_is_never_read_as_within() -> None:
    metric = np.array([1.0, 500.0])
    held = np.array([True, False])
    for valid in (None, ValidRange("c", "h", ALL_CLASSES, None, None, "")):
        assert validity.flag(metric, held, valid).tolist() == [NOT_STATED, NO_SEASON]


def test_each_cell_is_judged_on_the_range_of_its_maturity_class() -> None:
    table = validity.parse_table(
        table_text(GROUNDNUT, "groundnut,heat,f,m,30,1,low,s,,300,short,b,\n")
    )
    metric = np.array([[250.0, 250.0, 250.0]])
    held = np.ones_like(metric, dtype=bool)
    # Class 0 (none) and class 2 (long, no own row) take the range for all classes.
    classes = np.array([0, 1, 2], dtype=np.uint8)
    flags = validity.flag_by_class(
        metric, held, classes, ("short", "long"), table, "groundnut", "heat"
    )
    assert flags.tolist() == [[ABOVE, WITHIN, ABOVE]]
    with pytest.raises(ValueError, match="only 2 classes"):
        validity.flag_by_class(
            metric, held, np.array([3]), ("short", "long"), table, "groundnut", "heat"
        )


def test_the_share_counts_only_seasons_with_a_stated_range() -> None:
    flags = np.array(
        [[ABOVE, NOT_STATED, NO_SEASON], [WITHIN, NOT_STATED, NO_SEASON], [BELOW, NO_SEASON, 0]],
        dtype=np.int8,
    )
    share = validity.share_beyond(flags, axis=0)
    assert share.dtype == np.float32
    assert share[0] == pytest.approx(2 / 3)
    assert np.isnan(share[1])
    assert share[2] == 0.0


def test_the_snapshot_keeps_the_range_columns_and_records_its_source(tmp_path: Path) -> None:
    text = table_text(GROUNDNUT)
    csv_path = validity.write_snapshot(
        text, tmp_path, repository="https://example.org/evidence", commit="abc123"
    )
    lines = csv_path.read_text(encoding="utf-8").splitlines()
    assert lines[0].split(",") == list(validity.COLUMNS)
    assert "note" not in lines[0]
    assert validity.parse_table(csv_path.read_text(encoding="utf-8"))[0].high == 170.0
    source = json.loads((tmp_path / "loss_validity.json").read_text(encoding="utf-8"))
    assert source["commit"] == "abc123"
    assert source["path"] == "tables/loss_functions.csv"
    assert len(source["source_sha256"]) == len(source["snapshot_sha256"]) == 64


def test_the_snapshot_refuses_a_table_missing_a_kept_column(tmp_path: Path) -> None:
    text = "commodity,hazard,valid_metric_min,valid_metric_max,valid_cycle_class,valid_basis\n"
    with pytest.raises(ValueError, match="form"):
        validity.write_snapshot(text, tmp_path, repository="r", commit="c")


def test_the_shipped_snapshot_is_read_and_its_absence_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("importlib.resources.files", lambda _package: tmp_path)
    validity.load_table.cache_clear()
    try:
        with pytest.raises(FileNotFoundError, match="snapshot_loss_validity"):
            validity.load_table()
        (tmp_path / "data").mkdir()
        validity.write_snapshot(
            table_text(GROUNDNUT), tmp_path / "data", repository="r", commit="c"
        )
        assert validity.load_table()[0].commodity == "groundnut"
        assert validity.snapshot_source()["commit"] == "c"
        # Without a table the stage reads the shipped snapshot and records its source.
        layers = probability.validity_layers(
            np.array([[200.0]]),
            np.array([[True]]),
            ("year", "lat"),
            commodity="groundnut",
            hazard="heat",
        )
        assert layers["beyond_valid_range"].values.tolist() == [[ABOVE]]
        assert layers["beyond_valid_range"].attrs["valid_source_commit"] == "c"
    finally:
        validity.load_table.cache_clear()


def test_the_probability_stage_writes_the_flag_and_the_share() -> None:
    table = validity.parse_table(table_text(GROUNDNUT))
    metric = np.array([[[100.0, 200.0]], [[300.0, np.nan]]])  # year, lat, lon
    held = np.ones_like(metric, dtype=bool)
    layers = probability.validity_layers(
        metric,
        held,
        ("year", "lat", "lon"),
        commodity="groundnut",
        hazard="heat",
        table=table,
        source={"commit": "abc123"},
    )
    flag = layers["beyond_valid_range"]
    assert flag.dims == ("year", "lat", "lon")
    assert flag.values.tolist() == [[[WITHIN, ABOVE]], [[ABOVE, NO_SEASON]]]
    assert flag.attrs["valid_metric_max"] == 170.0
    assert flag.attrs["valid_metric_min"] == ""
    assert flag.attrs["valid_source_commit"] == "abc123"
    assert str(flag.attrs["flag_meanings"]).startswith("no_season within")
    share = layers["share_beyond_valid_range"]
    assert share.dims == ("lat", "lon")
    assert share.values.tolist() == [[0.5, 1.0]]


def test_the_probability_stage_passes_maturity_classes_through() -> None:
    table = validity.parse_table(
        table_text(GROUNDNUT, "groundnut,heat,f,m,30,1,low,s,,300,short,b,\n")
    )
    metric = np.array([[250.0, 250.0]])
    layers = probability.validity_layers(
        metric,
        np.ones_like(metric, dtype=bool),
        ("year", "cell"),
        commodity="groundnut",
        hazard="heat",
        table=table,
        cycle_class=np.array([1, 2]),
        class_names=("short", "long"),
    )
    flag = layers["beyond_valid_range"]
    assert flag.values.tolist() == [[WITHIN, ABOVE]]
    assert "by maturity class" in str(flag.attrs["comment"])
    assert "valid_source_commit" not in flag.attrs


def test_the_probability_stage_needs_year_first() -> None:
    with pytest.raises(ValueError, match="start with 'year'"):
        probability.validity_layers(
            np.zeros((2, 3)),
            np.ones((2, 3), dtype=bool),
            ("lat", "year"),
            commodity="groundnut",
            hazard="heat",
            table=(),
        )


def test_an_unknown_function_is_flagged_as_having_no_range() -> None:
    layers = probability.validity_layers(
        np.array([[1.0]]),
        np.array([[True]]),
        ("year", "lat"),
        commodity="none",
        hazard="heat",
        table=(),
    )
    assert layers["beyond_valid_range"].values.tolist() == [[NOT_STATED]]
    assert "valid_metric_max" not in layers["beyond_valid_range"].attrs
