"""Run one stage: find its output, skip it if it is there, build it safely if not."""

from __future__ import annotations

import importlib
import logging
import shutil
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import JsonValue

from cc4a_hazards import provenance
from cc4a_hazards.config import RunConfig, data_root
from cc4a_hazards.errors import CheckFailedError, MissingInputError, StageNotBuiltError
from cc4a_hazards.stages import Stage, get_stage, stage_key

log = logging.getLogger(__name__)

KEY_LENGTH = 16
"""Characters of the stage key used in directory names."""

Builder = Callable[[RunConfig, Mapping[str, Path], Path], dict[str, JsonValue]]
"""A stage's code: ``(settings, inputs by stage name, directory to fill) -> details``."""


@dataclass(frozen=True)
class StageResult:
    """What running a stage did.

    Parameters
    ----------
    stage
        Stage name.
    key
        The stage key, see :func:`cc4a_hazards.stages.stage_key`.
    path
        The finished output directory.
    status
        ``"built"`` if the stage ran, ``"up to date"`` if its output was already there.
    """

    stage: str
    key: str
    path: Path
    status: Literal["built", "up to date"]


def output_dir(cfg: RunConfig, stage: Stage) -> Path:
    """Return where a stage's output lives: ``<data root>/<run>/<stage>/<key>``."""
    return data_root() / cfg.name / stage.name / stage_key(stage, cfg)[:KEY_LENGTH]


def is_complete(directory: Path) -> bool:
    """Report whether a directory holds a finished stage output."""
    return (directory / provenance.FILENAME).is_file()


def _builder(stage: Stage) -> Builder:
    if stage.builder is None:
        raise StageNotBuiltError(f"stage '{stage.name}' is not built yet (phase {stage.phase})")
    module, _, function = stage.builder.partition(":")
    found: Builder = getattr(importlib.import_module(module), function)
    return found


def execute(cfg: RunConfig, name: str, *, force: bool = False) -> StageResult:
    """Run a stage, unless its output for these settings is already complete.

    The output is built in a sibling directory with a temporary name. Its
    provenance record is written last and the directory is then renamed, so a
    directory with the final name is always a finished output. A failed or
    interrupted build leaves nothing at the final name.

    A stage marked as resumable keeps its unfinished directory when a build is
    interrupted, and carries on from it next time. A lock file stops two
    processes from building the same output at once.

    Parameters
    ----------
    cfg
        The run settings.
    name
        Stage name.
    force
        Rebuild even if the output is there.

    Returns
    -------
    StageResult
        Where the output is and whether it was built now.

    Raises
    ------
    StageNotBuiltError
        If the stage has no code yet.
    MissingInputError
        If a stage this one reads has no finished output for these settings.
    CheckFailedError
        If the data failed a check.
    """
    stage = get_stage(name)
    build = _builder(stage)
    final = output_dir(cfg, stage)
    key = stage_key(stage, cfg)
    forced = final.with_name(f"{final.name}.forced")
    # A forced rebuild that was interrupted is carried on, not reported as done.
    force = force or forced.exists()
    if is_complete(final) and not force:
        return StageResult(stage.name, key, final, "up to date")

    inputs: dict[str, Path] = {}
    for needed in stage.needs:
        path = output_dir(cfg, get_stage(needed))
        if not is_complete(path):
            raise MissingInputError(f"stage '{name}' reads '{needed}', which has not been run")
        inputs[needed] = path

    final.parent.mkdir(parents=True, exist_ok=True)
    lock = final.with_name(f"{final.name}.lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as err:
        raise RuntimeError(
            f"{lock} exists: another process is building this output, or a build was "
            "killed. If no build is running, delete the file and run again"
        ) from err
    try:
        if is_complete(final) and not force:
            # Another process finished this output between the first look and the lock.
            return StageResult(stage.name, key, final, "up to date")
        partial = _partial_dir(final, stage, force, forced)
        # The commit is read before the build: it is the code that is about to run.
        code = provenance.git_state()
        try:
            details = build(cfg, inputs, partial)
            provenance.write(provenance.record(cfg, stage, details, code), partial)
            replaced = None
            if final.exists():
                replaced = final.with_name(f"{final.name}.replaced-{uuid.uuid4().hex[:8]}")
                final.replace(replaced)
            partial.replace(final)
            if replaced is not None:
                shutil.rmtree(replaced, ignore_errors=True)
            _clear_scratch(final, forced)
        except BaseException as err:
            if stage.resumable and not isinstance(err, CheckFailedError):
                log.warning("%s: stopped, kept %s to carry on from", stage.name, partial)
            else:
                shutil.rmtree(partial, ignore_errors=True)
                _clear_scratch(final, forced)
            raise
    finally:
        lock.unlink(missing_ok=True)
    log.info("%s: built %s", stage.name, final)
    return StageResult(stage.name, key, final, "built")


def _partial_dir(final: Path, stage: Stage, force: bool, forced: Path) -> Path:
    """Return the directory to build in, clearing what earlier builds left.

    A stage that can resume builds under a fixed name, ``<key>.partial``, and
    finds there whatever an interrupted build wrote. Any other stage starts in
    an empty directory with a random suffix.

    A forced rebuild of a resumable stage starts from nothing and leaves a
    marker, ``<key>.forced``. While the marker is there the rebuild is carried
    on by any later run, forced or not, until it completes.
    """
    for stale in final.parent.glob(f"{final.name}.partial-*"):
        shutil.rmtree(stale, ignore_errors=True)
    kept = final.with_name(f"{final.name}.partial")
    if not stage.resumable:
        partial = final.with_name(f"{final.name}.partial-{uuid.uuid4().hex[:8]}")
        partial.mkdir()
        return partial
    if force and not forced.exists():
        shutil.rmtree(kept, ignore_errors=True)
        for scratch in final.parent.glob(f"{final.name}.partial.*"):
            scratch.unlink(missing_ok=True)
        forced.touch()
    kept.mkdir(exist_ok=True)
    return kept


def _clear_scratch(final: Path, forced: Path) -> None:
    """Remove the marker and scratch files of a build that is over."""
    forced.unlink(missing_ok=True)
    for scratch in final.parent.glob(f"{final.name}.partial.*"):
        scratch.unlink(missing_ok=True)


def scratch_file(out: Path, name: str) -> Path:
    """Return a path beside a build directory for state that is not part of the output.

    The file survives an interrupted build and is removed once the output is
    complete. Only a resumable stage has a use for it.
    """
    return out.with_name(f"{out.name}.{name}")
