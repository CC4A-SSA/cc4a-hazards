"""Command line interface: one command per pipeline stage."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Annotated

import typer
import yaml
from pydantic import ValidationError

from cc4a_hazards import __version__
from cc4a_hazards.config import RunConfig, load_run
from cc4a_hazards.crops import (
    heat_thresholds,
    heat_window,
    load_temperature_profiles,
    stage_windows,
    window_thresholds,
)
from cc4a_hazards.errors import CheckFailedError, MissingInputError, StageNotBuiltError
from cc4a_hazards.runner import execute
from cc4a_hazards.stages import STAGES, Stage, stage_key

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Observed climate-hazard pipeline for the CC4A adaptation baseline.",
)

RunFile = Annotated[
    Path,
    typer.Argument(exists=True, dir_okay=False, readable=True, help="Run settings file (YAML)."),
]


def _version(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit


@app.callback()
def _main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version, is_eager=True, help="Show the version."),
    ] = False,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Report progress while a stage runs.")
    ] = False,
) -> None:
    logging.basicConfig(
        level=logging.INFO if verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )


def _load(run: Path) -> RunConfig:
    try:
        return load_run(run)
    except (ValidationError, ValueError, yaml.YAMLError) as err:
        typer.echo(f"{run}: invalid run settings\n{err}", err=True)
        raise typer.Exit(code=1) from err


@app.command()
def info(run: RunFile) -> None:
    """Validate a run settings file and print what it describes."""
    cfg = _load(run)
    grid = cfg.grid()
    typer.echo(f"run            {cfg.name}")
    typer.echo(f"years          {cfg.first_year}-{cfg.last_year}")
    typer.echo(f"grid           {grid.nrows} x {grid.ncols} cells at {grid.res} deg")
    typer.echo(f"extent         W {grid.west}  S {grid.south}  E {grid.east}  N {grid.north}")
    for key, src in ("rainfall", cfg.sources.rainfall), ("tmax", cfg.sources.tmax):
        typer.echo(f"source         {key} @ {src.revision[:12]}")
    typer.echo(f"settings_hash  {cfg.settings_hash()}")
    for stage in STAGES:
        if stage.builder is not None:
            typer.echo(f"stage key      {stage.name} {stage_key(stage, cfg)[:16]}")


@app.command()
def stages() -> None:
    """List the pipeline stages in run order."""
    for stage in STAGES:
        typer.echo(f"{stage.name:<12} phase {stage.phase}  {stage.summary}")


@app.command()
def crops() -> None:
    """List the crops with temperature thresholds and what each can support."""
    typer.echo(f"{'crop':<18} {'code':<5} {'stages':>6} {'ceiling':>7} {'air':>4}  cycle days")
    for crop, profiles in load_temperature_profiles().items():
        windows = stage_windows(crop)
        if windows is None:
            cycle = "not given"
        else:
            longest = windows[-1].end_max
            cycle = f"{windows[-1].end_min}-{longest}" if longest else f"{windows[-1].end_min}+"
        tiers = [heat_thresholds(stage) for stage in profiles]
        typer.echo(
            f"{crop:<18} {profiles[0].mapspam_code or '-':<5} {len(profiles):>6} "
            f"{sum(t is not None and t.extreme is not None for t in tiers):>7} "
            f"{sum(t is not None for t in tiers):>4}  {cycle}"
        )


def _degrees(value: float | None) -> str:
    return "-" if value is None else f"{value:g}"


@app.command(name="heat-windows")
def heat_windows() -> None:
    """List each crop's heat window and the thresholds of its three heat tiers."""
    typer.echo(
        f"{'crop':<18} {'window':<12} {'stages':<7} {'starts':<7} {'days':<7} "
        f"{'moderate':>8} {'severe':>7} {'extreme':>7}"
    )
    for crop, profiles in load_temperature_profiles().items():
        window = heat_window(crop)
        tiers = window_thresholds(crop)
        if window.start_min is None:
            starts = days = "-"
        else:
            starts = f"{window.start_min}-{window.start_max}"
            days = (
                f"{window.days_min}-{window.days_max}" if window.days_max else f"{window.days_min}+"
            )
        span = f"{window.first_stage}-{window.last_stage}/{len(profiles)}"
        typer.echo(
            f"{crop:<18} {window.kind:<12} {span:<7} {starts:<7} {days:<7} "
            f"{_degrees(tiers.moderate if tiers else None):>8} "
            f"{_degrees(tiers.severe if tiers else None):>7} "
            f"{_degrees(tiers.extreme if tiers else None):>7}"
        )


NOT_BUILT = 3
CHECKS_FAILED = 4


def _register(stage: Stage) -> None:
    def command(
        run: RunFile,
        force: Annotated[
            bool, typer.Option("--force", help="Rebuild even if the output is already there.")
        ] = False,
    ) -> None:
        cfg = _load(run)
        try:
            result = execute(cfg, stage.name, force=force)
        except StageNotBuiltError as err:
            typer.echo(f"{err}. Run settings '{cfg.name}' are valid.", err=True)
            raise typer.Exit(code=NOT_BUILT) from err
        except CheckFailedError as err:
            typer.echo(f"{stage.name}: check failed, nothing written\n{err}", err=True)
            raise typer.Exit(code=CHECKS_FAILED) from err
        except (MissingInputError, RuntimeError) as err:
            typer.echo(f"{stage.name}: {err}", err=True)
            raise typer.Exit(code=1) from err
        typer.echo(f"{result.status}  {result.path}")

    built = "" if stage.builder else " Not built yet."
    command.__doc__ = f"{stage.summary}{built}"
    app.command(name=stage.name)(command)


for _stage in STAGES:
    _register(_stage)
