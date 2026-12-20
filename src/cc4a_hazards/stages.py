"""The pipeline stages, in run order, and the key that identifies each stage's output."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from pydantic import JsonValue

from cc4a_hazards import validity
from cc4a_hazards.config import RunConfig


@dataclass(frozen=True)
class Stage:
    """One pipeline stage.

    Parameters
    ----------
    name
        Command name.
    phase
        Build phase in which the stage is delivered.
    summary
        One line on what the stage does.
    settings
        The run settings the stage's output depends on. A change to any other
        setting does not rebuild it.
    sources
        The daily sources the stage reads.
    needs
        The stages whose output this one reads.
    version
        Raised when a code change would alter the output for the same settings.
    builder
        Where the code that builds the output lives, as ``module:function``.
        ``None`` until the stage is built.
    resumable
        True if the builder can carry on from what an interrupted build left.
        Its unfinished directory is then kept when a build fails for a reason
        other than a failed check.
    evidence
        True if the stage reads the loss-function snapshot shipped with the
        package (decision 0022). The snapshot's checksum then enters the key, so
        a remade snapshot gives a new output (decision 0008).
    """

    name: str
    phase: int
    summary: str
    settings: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    version: int = 1
    builder: str | None = None
    resumable: bool = False
    evidence: bool = False


STAGES: tuple[Stage, ...] = (
    Stage(
        "acquire",
        1,
        "Copy the pinned daily cubes for the run's box and years, and check them.",
        settings=("bbox", "resolution_deg", "first_year", "last_year"),
        sources=("rainfall", "tmax"),
        builder="cc4a_hazards.acquire:build",
        resumable=True,
    ),
    Stage(
        "acquire-tmin",
        1,
        "Copy the pinned daily minimum temperature for the run's box and years, and check it.",
        settings=("bbox", "resolution_deg", "first_year", "last_year"),
        sources=("tmin",),
        needs=("acquire",),
        builder="cc4a_hazards.acquire:build_tmin",
        resumable=True,
    ),
    Stage(
        "tmax-offset",
        1,
        "Estimate the offset of the temperature source in every cell, from station offsets.",
        settings=("tmax_correction",),
        sources=("tmax",),
        needs=("acquire",),
        builder="cc4a_hazards.tmax_offset:build",
    ),
    Stage(
        "tmin-offset",
        1,
        "Estimate the offset of the source's minimum temperature in every cell (decision 0027).",
        settings=("tmin_correction",),
        sources=("tmin",),
        needs=("acquire", "acquire-tmin"),
        builder="cc4a_hazards.tmax_offset:build_tmin",
    ),
    Stage(
        "dekads",
        1,
        "Reduce daily rainfall and temperature to ten-day sums, counts and degree days.",
        settings=("heat_thresholds_c", "degree_day_bases_c", "tmax_offset_shift_se"),
        needs=("acquire", "acquire-tmin", "tmax-offset", "tmin-offset"),
        version=4,
        builder="cc4a_hazards.dekad_cube:build",
    ),
    Stage(
        "onset",
        2,
        "Find each cell's rainy seasons and their onset and cessation in every year.",
        needs=("acquire",),
        version=2,
        builder="cc4a_hazards.onset:build",
    ),
    Stage(
        "calendar",
        2,
        "Build the season calendar: start, length, seasons and weights per cell.",
        settings=("cycle_zones", "rice_calendar"),
        needs=("onset", "dekads"),
        version=9,
        builder="cc4a_hazards.season_calendar:build",
    ),
    Stage(
        "zones",
        2,
        "Climate zones of every cell: warmth, dryness, rainy seasons, growing period.",
        settings=("zone_countries",),
        needs=("dekads", "onset"),
        builder="cc4a_hazards.zone_layers:build",
    ),
    Stage(
        "seasons",
        3,
        "Sum the dekadal cube over each season window, per crop and year.",
        needs=("calendar", "onset", "dekads"),
        version=4,
        builder="cc4a_hazards.seasons:build",
        evidence=True,
    ),
    Stage(
        "perennials",
        3,
        "Drought windows, harvests and percentile tiers of perennial crops (decision 0030).",
        needs=("calendar", "onset", "dekads"),
        settings=("cane_irrigation",),
        version=2,
        builder="cc4a_hazards.perennials:build",
        evidence=True,
    ),
    Stage("probability", 3, "Classify seasons by severity and combine seasons by weight."),
    Stage("exposure", 4, "Multiply hazard probability by crop production."),
    Stage("admin", 4, "Total the results by administrative unit."),
    Stage("publish", 5, "Run release checks, record versions and upload."),
)


def get_stage(name: str) -> Stage:
    """Return the stage with the given name.

    Raises
    ------
    KeyError
        If there is no such stage.
    """
    for stage in STAGES:
        if stage.name == name:
            return stage
    raise KeyError(name)


def stage_settings(stage: Stage, cfg: RunConfig) -> dict[str, JsonValue]:
    """Return the run settings a stage depends on, in JSON form."""
    dumped = cfg.model_dump(mode="json")
    return {key: dumped[key] for key in stage.settings}


def stage_key(stage: Stage, cfg: RunConfig) -> str:
    """Return the SHA-256 that identifies a stage's output for a run.

    The key covers the stage's name and version, the settings and source
    revisions it depends on, the keys of the stages it reads and, for a stage
    that reads the loss-function snapshot, the snapshot's checksum. Two runs that
    agree on all of these produce the same output, whatever else differs in
    their settings files.

    Parameters
    ----------
    stage
        The stage.
    cfg
        The run settings.

    Returns
    -------
    str
        Hexadecimal digest.
    """
    sources = cfg.sources.model_dump(mode="json")
    parts: dict[str, JsonValue] = {
        "stage": stage.name,
        "version": stage.version,
        "settings": stage_settings(stage, cfg),
        "sources": {key: sources[key] for key in stage.sources},
        "needs": {name: stage_key(get_stage(name), cfg) for name in stage.needs},
    }
    if stage.evidence:
        # Only added for such stages, so every other stage keeps its key.
        parts["evidence_snapshot_sha256"] = validity.snapshot_source()["snapshot_sha256"]
    blob = json.dumps(
        parts,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode()).hexdigest()
