"""Provenance: what produced an output, from which sources, with which settings."""

from __future__ import annotations

import datetime as dt
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from pydantic import BaseModel, ConfigDict, JsonValue

from cc4a_hazards import __version__
from cc4a_hazards.config import RunConfig, Source
from cc4a_hazards.stages import Stage, get_stage, stage_key, stage_settings

FILENAME = "provenance.json"
_PACKAGE_DIR = Path(__file__).resolve().parent
_LIBRARIES = ("numpy", "zarr", "xarray", "numcodecs")


class Provenance(BaseModel):
    """The record written last into every stage output.

    Its presence marks the output as complete.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    stage: str
    stage_version: int
    stage_key: str
    run: str
    settings: dict[str, JsonValue]
    settings_hash: str
    upstream: dict[str, str]
    sources: dict[str, Source]
    code_version: str
    git_commit: str | None
    git_dirty: bool | None
    created_utc: str
    libraries: dict[str, str]
    details: dict[str, JsonValue]


def _git(args: list[str], cwd: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout


def git_state(package_dir: Path | None = None) -> tuple[str | None, bool | None]:
    """Return the commit of the code that is running, and whether it has local changes.

    The commit is looked up from where the package's files are, not from the
    directory the command was started in. It is ``None`` unless those files are
    tracked in a git checkout: an installed copy, or a checkout with no commit
    yet, has no commit to report.

    Parameters
    ----------
    package_dir
        Directory holding the package's files. Defaults to this package.

    Returns
    -------
    tuple
        ``(commit, dirty)``. ``dirty`` is ``None`` when there is no commit.
    """
    where = package_dir or _PACKAGE_DIR
    tracked = _git(["ls-files", "--error-unmatch", "__init__.py"], where)
    commit = _git(["rev-parse", "HEAD"], where) if tracked else None
    if not commit or not commit.strip():
        return None, None
    status = _git(["status", "--porcelain"], where)
    return commit.strip(), None if status is None else bool(status.strip())


def _library_versions() -> dict[str, str]:
    found: dict[str, str] = {}
    for name in _LIBRARIES:
        try:
            found[name] = version(name)
        except PackageNotFoundError:
            continue
    return found


def record(
    cfg: RunConfig,
    stage: Stage,
    details: dict[str, JsonValue],
    code: tuple[str | None, bool | None] | None = None,
) -> Provenance:
    """Build the provenance record of a stage output.

    Parameters
    ----------
    cfg
        The run settings.
    stage
        The stage that produced the output.
    details
        What the stage reports about its own output: sizes, counts, check results.
    code
        The commit and its state as :func:`git_state` gave them before the
        build started. Read now if not given.

    Returns
    -------
    Provenance
        The record.
    """
    commit, dirty = git_state() if code is None else code
    sources = cfg.sources.model_dump()
    return Provenance(
        stage=stage.name,
        stage_version=stage.version,
        stage_key=stage_key(stage, cfg),
        run=cfg.name,
        settings=stage_settings(stage, cfg),
        settings_hash=cfg.settings_hash(),
        upstream={name: stage_key(get_stage(name), cfg) for name in stage.needs},
        sources={key: Source.model_validate(sources[key]) for key in stage.sources},
        code_version=__version__,
        git_commit=commit,
        git_dirty=dirty,
        created_utc=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        libraries=_library_versions(),
        details=details,
    )


def write(provenance: Provenance, directory: Path) -> Path:
    """Write a provenance record into a stage output directory."""
    path = directory / FILENAME
    path.write_text(provenance.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def read(directory: Path) -> Provenance:
    """Read the provenance record of a stage output."""
    return Provenance.model_validate_json((directory / FILENAME).read_text(encoding="utf-8"))
