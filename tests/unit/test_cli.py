from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from cc4a_hazards import __version__
from cc4a_hazards.cli import app
from cc4a_hazards.config import DATA_ROOT_ENV, RunConfig, load_run
from cc4a_hazards.stages import STAGES
from tests import synthetic
from tests.conftest import MakeRun

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == __version__


def test_info_prints_the_settings_hash(kenya_run: Path) -> None:
    result = runner.invoke(app, ["info", str(kenya_run)])
    assert result.exit_code == 0
    assert load_run(kenya_run).settings_hash() in result.output
    assert "210 x 170" in result.output


def test_stages_lists_every_stage_in_order() -> None:
    result = runner.invoke(app, ["stages"])
    assert result.exit_code == 0
    assert [line.split()[0] for line in result.output.splitlines()] == [s.name for s in STAGES]


@pytest.mark.parametrize("stage", [s.name for s in STAGES if s.builder is None])
def test_unbuilt_stage_says_so_and_exits_3(stage: str, kenya_run: Path) -> None:
    result = runner.invoke(app, [stage, str(kenya_run)])
    assert result.exit_code == 3
    assert "not built yet" in result.output


def _run_file(tmp_path: Path, cfg: RunConfig) -> Path:
    path = tmp_path / "run.yaml"
    path.write_text(yaml.safe_dump(cfg.model_dump(mode="json")), encoding="utf-8")
    return path


def test_built_stages_run_and_report_where_the_output_is(
    make_run: MakeRun, tmp_path: Path, data_dir: Path
) -> None:
    run = _run_file(tmp_path, make_run())
    missing = runner.invoke(app, ["dekads", str(run)])
    assert missing.exit_code == 1
    assert "reads 'acquire', which has not been run" in missing.output

    first = runner.invoke(app, ["acquire", str(run)])
    assert first.exit_code == 0, first.output
    status, path = first.output.split()
    assert status == "built"
    assert Path(path).parent == data_dir / "synthetic" / "acquire"

    again = runner.invoke(app, ["acquire", str(run)])
    assert again.output.split() == ["up", "to", "date", path]
    assert runner.invoke(app, ["--verbose", "acquire", str(run), "--force"]).output.startswith(
        "built"
    )
    assert runner.invoke(app, ["acquire-tmin", str(run)]).exit_code == 0
    assert runner.invoke(app, ["tmax-offset", str(run)]).exit_code == 0
    assert runner.invoke(app, ["tmin-offset", str(run)]).exit_code == 0
    assert runner.invoke(app, ["dekads", str(run)]).exit_code == 0

    info = runner.invoke(app, ["info", str(run)])
    assert f"stage key      acquire {Path(path).name}" in info.output


def test_failed_checks_exit_4_and_write_nothing(
    make_run: MakeRun, tmp_path: Path, data_dir: Path
) -> None:
    spec = synthetic.tmax_spec()
    spec.units = "K"
    run = _run_file(tmp_path, make_run(tmax=spec))
    result = runner.invoke(app, ["acquire", str(run)])
    assert result.exit_code == 4
    assert "check failed, nothing written" in result.output
    assert "units are 'K'" in result.output
    assert list((data_dir / "synthetic" / "acquire").iterdir()) == []


def test_a_missing_data_directory_exits_1(
    make_run: MakeRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _run_file(tmp_path, make_run())
    monkeypatch.delenv(DATA_ROOT_ENV)
    result = runner.invoke(app, ["acquire", str(run)])
    assert result.exit_code == 1
    assert DATA_ROOT_ENV in result.output


def test_invalid_settings_exit_1(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("name: bad\n", encoding="utf-8")
    result = runner.invoke(app, ["info", str(path)])
    assert result.exit_code == 1
    assert "invalid run settings" in result.output


def test_crops_lists_every_crop_with_its_coverage() -> None:
    result = runner.invoke(app, ["crops"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    assert len(lines) == 17
    assert lines[1].split() == ["maize", "maiz", "6", "6", "6", "60-85"]
    assert "cassava" in result.output
    assert "not given" in result.output


def test_heat_windows_lists_every_crop_with_its_thresholds() -> None:
    result = runner.invoke(app, ["heat-windows"])
    assert result.exit_code == 0
    lines = [line.split() for line in result.output.splitlines()]
    assert len(lines) == 17
    assert lines[1] == [
        "maize",
        "reproductive",
        "3-5/6",
        "24-34",
        "24-34",
        "28.25",
        "32.75",
        "37.25",
    ]
    assert ["cassava", "season", "1-6/6", "-", "-", "26.25", "-", "-"] in lines
    assert ["cowpea", "reproductive", "4-5/5", "36-51", "24+", "29.25", "33.75", "38.25"] in lines
