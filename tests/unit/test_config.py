from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from cc4a_hazards.config import DATA_ROOT_ENV, RunConfig, data_root, load_run


def _raw(path: Path) -> dict[str, object]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def test_kenya_smoke_loads(kenya_run: Path) -> None:
    cfg = load_run(kenya_run)
    assert cfg.name == "kenya-smoke"
    assert cfg.grid().shape == (210, 170)
    assert cfg.sources.rainfall.variable == "precip"
    assert cfg.sources.tmax.variable == "Tmax"
    assert cfg.sources.tmax.location().endswith(
        f"/resolve/{cfg.sources.tmax.revision}/chirts-era5-daily.zarr"
    )
    ladder = cfg.heat_thresholds_tenths()
    assert (ladder[0], ladder[1], ladder[-1], len(ladder)) == (240, 245, 460, 45)


def test_settings_hash_ignores_key_order_and_tracks_changes(kenya_run: Path) -> None:
    raw = _raw(kenya_run)
    a = RunConfig.model_validate(raw)
    b = RunConfig.model_validate(dict(reversed(list(raw.items()))))
    c = RunConfig.model_validate({**raw, "last_year": 2024})
    assert a.settings_hash() == b.settings_hash()
    assert a.settings_hash() != c.settings_hash()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"colour": "red"}, "Extra inputs"),
        ({"last_year": 1990}, "last_year is before first_year"),
        ({"heat_thresholds_c": [35, 35]}, "strictly increasing"),
        ({"heat_thresholds_c": [28.65]}, "multiples of 0.1"),
        ({"degree_day_bases_c": [30, 8]}, "degree_day_bases_c must be strictly increasing"),
        ({"degree_day_bases_c": [32.55]}, "degree_day_bases_c must be multiples of 0.1"),
        ({"degree_day_bases_c": [-5]}, "between 0 and 50"),
        ({"sources": {}}, "rainfall"),
        ({"bbox": {"west": 10, "south": 0, "east": 5, "north": 1}}, "west < east"),
        ({"name": "Kenya Smoke"}, "pattern"),
    ],
)
def test_bad_settings_are_rejected(
    kenya_run: Path, change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        RunConfig.model_validate({**_raw(kenya_run), **change})


def test_non_mapping_file_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "run.yaml"
    path.write_text("- just\n- a list\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected a YAML mapping"):
        load_run(path)


def test_data_root_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv(DATA_ROOT_ENV, raising=False)
    with pytest.raises(RuntimeError, match=DATA_ROOT_ENV):
        data_root()
    monkeypatch.setenv(DATA_ROOT_ENV, str(tmp_path))
    assert data_root() == tmp_path


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("revision", "main", "pattern"),
        ("revision", "e9466d3", "pattern"),
        ("variable", "", "at least 1 character"),
    ],
)
def test_a_source_must_be_pinned_to_a_full_commit(
    kenya_run: Path, field: str, value: str, message: str
) -> None:
    raw = _raw(kenya_run)
    sources = raw["sources"]
    assert isinstance(sources, dict)
    sources["rainfall"][field] = value
    with pytest.raises(ValidationError, match=message):
        RunConfig.model_validate(raw)


def test_an_unknown_source_name_is_rejected(kenya_run: Path) -> None:
    raw = _raw(kenya_run)
    sources = raw["sources"]
    assert isinstance(sources, dict)
    sources["chirp_v3"] = sources["rainfall"]
    with pytest.raises(ValidationError, match="Extra inputs"):
        RunConfig.model_validate(raw)
