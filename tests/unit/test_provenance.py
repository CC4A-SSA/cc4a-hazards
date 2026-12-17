import subprocess
from pathlib import Path

from cc4a_hazards import __version__
from cc4a_hazards.provenance import Provenance, git_state, read, record, write
from cc4a_hazards.stages import get_stage, stage_key
from tests.conftest import MakeRun


def test_record_round_trips_through_its_file(make_run: MakeRun, tmp_path: Path) -> None:
    cfg = make_run()
    stage = get_stage("acquire")
    rec = record(cfg, stage, {"cells": 3})
    assert rec.stage == "acquire"
    assert rec.stage_version == stage.version
    assert rec.stage_key == stage_key(stage, cfg)
    assert rec.code_version == __version__
    assert rec.settings["first_year"] == 2020
    assert rec.details == {"cells": 3}
    assert rec.created_utc.endswith("+00:00")
    path = write(rec, tmp_path)
    assert path.name == "provenance.json"
    assert read(tmp_path) == rec
    assert Provenance.model_validate_json(path.read_text(encoding="utf-8")) == rec


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def test_git_state_follows_the_package_files_not_the_working_directory(tmp_path: Path) -> None:
    assert git_state(tmp_path) == (None, None)

    _git(tmp_path, "init", "-q")
    (tmp_path / "__init__.py").write_text("", encoding="utf-8")
    assert git_state(tmp_path) == (None, None)  # a checkout, but the file is not tracked

    _git(tmp_path, "add", "__init__.py")
    assert git_state(tmp_path) == (None, None)  # tracked, but no commit yet

    _git(tmp_path, "commit", "-q", "-m", "first")
    commit, dirty = git_state(tmp_path)
    assert commit is not None
    assert len(commit) == 40
    assert dirty is False

    (tmp_path / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    assert git_state(tmp_path) == (commit, True)
