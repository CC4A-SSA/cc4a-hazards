from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import pytest
import xarray as xr
from numpy.typing import NDArray
from pydantic import JsonValue

from cc4a_hazards import acquire, provenance, runner, validity
from cc4a_hazards.config import RunConfig
from cc4a_hazards.errors import CheckFailedError, MissingInputError, StageNotBuiltError
from cc4a_hazards.runner import execute, is_complete, output_dir
from cc4a_hazards.sources import DailyCube, Throttle, read_block
from cc4a_hazards.stages import STAGES, get_stage, stage_key
from tests import synthetic
from tests.conftest import MakeRun


def test_a_stage_runs_once_then_reports_up_to_date(make_run: MakeRun, data_dir: Path) -> None:
    cfg = make_run()
    first = execute(cfg, "acquire")
    assert first.status == "built"
    assert first.path == data_dir / "synthetic" / "acquire" / first.key[:16]
    assert is_complete(first.path)
    stamp = (first.path / provenance.FILENAME).stat().st_mtime_ns

    again = execute(cfg, "acquire")
    assert again.status == "up to date"
    assert again.path == first.path
    assert (first.path / provenance.FILENAME).stat().st_mtime_ns == stamp

    forced = execute(cfg, "acquire", force=True)
    assert forced.status == "built"
    assert (first.path / provenance.FILENAME).stat().st_mtime_ns != stamp
    assert [p.name for p in first.path.parent.iterdir()] == [first.key[:16]]


def test_the_record_written_last_says_what_made_the_output(make_run: MakeRun) -> None:
    cfg = make_run()
    execute(cfg, "acquire")
    execute(cfg, "acquire-tmin")
    execute(cfg, "tmax-offset")
    execute(cfg, "tmin-offset")
    result = execute(cfg, "dekads")
    record = provenance.read(result.path)
    assert record.stage == "dekads"
    assert record.stage_key == result.key
    assert record.run == "synthetic"
    assert record.settings == {
        "heat_thresholds_c": [25.0, 30.0, 30.5, 35.0, 40.0],
        "degree_day_bases_c": [8.0, 30.0],
        "tmax_offset_shift_se": 0.0,
    }
    assert record.upstream == {
        "acquire": stage_key(get_stage("acquire"), cfg),
        "acquire-tmin": stage_key(get_stage("acquire-tmin"), cfg),
        "tmax-offset": stage_key(get_stage("tmax-offset"), cfg),
        "tmin-offset": stage_key(get_stage("tmin-offset"), cfg),
    }
    assert record.sources == {}
    assert record.details["dekads"] == 72
    assert set(record.libraries) >= {"numpy", "zarr"}
    acquired = provenance.read(output_dir(cfg, get_stage("acquire")))
    assert set(acquired.sources) == {"rainfall", "tmax"}
    assert acquired.settings_hash == cfg.settings_hash()


def test_a_stage_whose_input_is_missing_says_which(make_run: MakeRun) -> None:
    with pytest.raises(MissingInputError, match="reads 'acquire', which has not been run"):
        execute(make_run(), "dekads")


def test_a_stage_without_code_says_so(make_run: MakeRun) -> None:
    with pytest.raises(StageNotBuiltError, match=r"'probability' is not built yet \(phase 3\)"):
        execute(make_run(), "probability")


def test_a_failed_build_leaves_nothing_behind(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    def half_done(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
        (out / "half.zarr").mkdir()
        raise CheckFailedError("bad data")

    monkeypatch.setattr(runner, "_builder", lambda stage: half_done)
    cfg = make_run()
    with pytest.raises(CheckFailedError, match="bad data"):
        execute(cfg, "acquire")
    final = output_dir(cfg, get_stage("acquire"))
    assert not final.exists()
    assert list(final.parent.iterdir()) == []


def test_leftovers_of_an_interrupted_build_are_cleared(make_run: MakeRun) -> None:
    cfg = make_run()
    final = output_dir(cfg, get_stage("acquire"))
    stale = final.with_name(f"{final.name}.partial-deadbeef")
    stale.mkdir(parents=True)
    (stale / "junk").write_text("x", encoding="utf-8")
    execute(cfg, "acquire")
    assert [p.name for p in final.parent.iterdir()] == [final.name]


def test_only_the_settings_a_stage_uses_change_its_key(make_run: MakeRun) -> None:
    base = make_run()
    acquire, dekads = get_stage("acquire"), get_stage("dekads")

    renamed = make_run(name="another-name")
    assert stage_key(acquire, renamed) == stage_key(acquire, base)
    assert stage_key(dekads, renamed) == stage_key(dekads, base)

    ladder = make_run(heat_thresholds_c=[30, 35])
    assert stage_key(acquire, ladder) == stage_key(acquire, base)
    assert stage_key(dekads, ladder) != stage_key(dekads, base)

    years = make_run(last_year=2020)
    assert stage_key(acquire, years) != stage_key(acquire, base)
    assert stage_key(dekads, years) != stage_key(dekads, base)

    sources = base.sources.model_dump()
    sources["tmax"]["revision"] = "1" * 40
    repinned = make_run(sources=sources)
    assert stage_key(acquire, repinned) != stage_key(acquire, base)
    assert stage_key(dekads, repinned) != stage_key(dekads, base)

    bases = make_run(degree_day_bases_c=[10, 30])
    assert stage_key(acquire, bases) == stage_key(acquire, base)
    assert stage_key(dekads, bases) != stage_key(dekads, base)


def test_a_remade_evidence_snapshot_changes_only_the_keys_of_stages_that_read_it(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    readers = {stage.name for stage in STAGES if stage.evidence}
    assert readers == {"seasons", "perennials"}
    before = {stage.name: stage_key(stage, cfg) for stage in STAGES}
    source = validity.snapshot_source()
    remade = {**source, "snapshot_sha256": "0" * 64}
    monkeypatch.setattr(validity, "snapshot_source", lambda: remade)
    after = {stage.name: stage_key(stage, cfg) for stage in STAGES}
    assert all(after[name] != before[name] for name in readers)
    assert {k: v for k, v in after.items() if k not in readers} == {
        k: v for k, v in before.items() if k not in readers
    }
    # A new commit with the same table keeps the key: the values cannot differ.
    monkeypatch.setattr(validity, "snapshot_source", lambda: {**source, "commit": "1" * 40})
    assert all(stage_key(get_stage(name), cfg) == before[name] for name in readers)


def test_minimum_temperature_does_not_change_the_key_of_the_daily_copy(make_run: MakeRun) -> None:
    base = make_run()
    acquire, nights = get_stage("acquire"), get_stage("acquire-tmin")
    onset, dekads = get_stage("onset"), get_stage("dekads")
    sources = base.sources.model_dump()
    sources["tmin"]["revision"] = "2" * 40
    repinned = make_run(sources=sources)
    assert stage_key(acquire, repinned) == stage_key(acquire, base)
    assert stage_key(onset, repinned) == stage_key(onset, base)
    assert stage_key(nights, repinned) != stage_key(nights, base)
    assert stage_key(dekads, repinned) != stage_key(dekads, base)
    sources["tmin"] = None
    without = make_run(sources=sources)
    assert stage_key(acquire, without) == stage_key(acquire, base)


def test_every_stage_names_real_settings_sources_and_stages(make_run: MakeRun) -> None:
    cfg = make_run()
    names = [stage.name for stage in STAGES]
    for stage in STAGES:
        assert set(stage.settings) <= set(RunConfig.model_fields)
        assert set(stage.sources) <= set(type(cfg.sources).model_fields)
        assert all(names.index(need) < names.index(stage.name) for need in stage.needs)
    with pytest.raises(KeyError):
        get_stage("nowhere")


def test_an_interrupted_copy_carries_on_where_it_stopped(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    remote_reads: list[int] = []

    def failing_after(limit: int) -> Callable[..., NDArray[np.int16]]:
        def read(
            cube: DailyCube,
            days: slice,
            rows: slice,
            cols: slice,
            throttle: Throttle | None = None,
        ) -> NDArray[np.int16]:
            if len(remote_reads) >= limit:
                raise OSError("connection dropped")
            remote_reads.append(days.start)
            return read_block(cube, days, rows, cols, throttle)

        return read

    monkeypatch.setattr(acquire, "WORKERS", 1)
    monkeypatch.setattr(acquire, "read_block", failing_after(4))
    with pytest.raises(OSError, match="connection dropped"):
        execute(cfg, "acquire")
    final = output_dir(cfg, get_stage("acquire"))
    kept = final.with_name(f"{final.name}.partial")
    assert not final.exists()
    assert runner.scratch_file(kept, "progress.json").is_file()
    assert not final.with_name(f"{final.name}.lock").exists()
    first_attempt = len(remote_reads)
    assert first_attempt == 4

    monkeypatch.setattr(acquire, "read_block", failing_after(10_000))
    result = execute(cfg, "acquire")
    assert result.status == "built"
    assert not kept.exists()
    assert sorted(p.name for p in final.iterdir()) == ["daily.zarr", "provenance.json"]
    assert [p.name for p in final.parent.iterdir()] == [final.name]
    details = provenance.read(final).details
    rain, tmax = details["rainfall"], details["tmax"]
    assert isinstance(rain, dict)
    assert isinstance(tmax, dict)
    total_blocks = 6 * 2  # days 31 to 762 in source chunks of 128, for two variables
    assert len(remote_reads) == total_blocks  # nothing was fetched twice
    assert rain["blocks_carried_over"] == 4
    assert tmax["blocks_carried_over"] == 0

    monkeypatch.setattr(acquire, "read_block", read_block)
    fresh = make_run(name="fresh")
    execute(fresh, "acquire")
    a = xr.open_zarr(final / "daily.zarr", mask_and_scale=False).load()
    b = xr.open_zarr(
        output_dir(fresh, get_stage("acquire")) / "daily.zarr", mask_and_scale=False
    ).load()
    xr.testing.assert_equal(a, b)


def test_a_failed_check_does_not_leave_a_copy_to_carry_on_from(make_run: MakeRun) -> None:
    spec = synthetic.tmax_spec()
    spec.units = "K"
    cfg = make_run(tmax=spec)
    with pytest.raises(CheckFailedError, match="units are 'K'"):
        execute(cfg, "acquire")
    final = output_dir(cfg, get_stage("acquire"))
    assert list(final.parent.iterdir()) == []


def test_a_lock_stops_two_builds_of_the_same_output(make_run: MakeRun) -> None:
    cfg = make_run()
    final = output_dir(cfg, get_stage("acquire"))
    final.parent.mkdir(parents=True)
    lock = final.with_name(f"{final.name}.lock")
    lock.touch()
    with pytest.raises(RuntimeError, match="another process is building this output"):
        execute(cfg, "acquire")
    lock.unlink()
    assert execute(cfg, "acquire").status == "built"


def test_force_starts_a_resumable_stage_from_nothing(make_run: MakeRun) -> None:
    cfg = make_run()
    final = output_dir(cfg, get_stage("acquire"))
    kept = final.with_name(f"{final.name}.partial")
    kept.mkdir(parents=True)
    (kept / "junk").write_text("x", encoding="utf-8")
    execute(cfg, "acquire", force=True)
    assert not (final / "junk").exists()
    assert [p.name for p in final.parent.iterdir()] == [final.name]


def _failing_after(limit: int, reads: list[int]) -> Callable[..., NDArray[np.int16]]:
    def read(
        cube: DailyCube, days: slice, rows: slice, cols: slice, throttle: Throttle | None = None
    ) -> NDArray[np.int16]:
        if len(reads) >= limit:
            raise OSError("connection dropped")
        reads.append(days.start)
        return read_block(cube, days, rows, cols, throttle)

    return read


def test_an_interrupted_forced_rebuild_is_carried_on(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    first = execute(cfg, "acquire")
    reads: list[int] = []
    monkeypatch.setattr(acquire, "WORKERS", 1)
    monkeypatch.setattr(acquire, "read_block", _failing_after(8, reads))
    with pytest.raises(OSError, match="connection dropped"):
        execute(cfg, "acquire", force=True)
    assert is_complete(first.path)  # the old output is still in place

    monkeypatch.setattr(acquire, "read_block", _failing_after(10_000, reads))
    again = execute(cfg, "acquire")  # not forced, yet it must not say "up to date"
    assert again.status == "built"
    assert len(reads) == 12  # 8 before the drop, 4 after: nothing fetched twice
    assert [p.name for p in first.path.parent.iterdir()] == [first.path.name]
    assert execute(cfg, "acquire").status == "up to date"


def test_a_failure_after_the_copy_is_complete_refetches_nothing(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    reads: list[int] = []
    monkeypatch.setattr(acquire, "read_block", _failing_after(10_000, reads))
    real_write = provenance.write

    def disk_full(record: provenance.Provenance, directory: Path) -> Path:
        raise OSError("no space left on device")

    monkeypatch.setattr(provenance, "write", disk_full)
    with pytest.raises(OSError, match="no space left"):
        execute(cfg, "acquire")
    assert len(reads) == 12
    monkeypatch.setattr(provenance, "write", real_write)
    assert execute(cfg, "acquire").status == "built"
    assert len(reads) == 12


def test_an_output_finished_by_another_process_is_not_rebuilt(
    make_run: MakeRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = make_run()
    answers = iter([False, True])
    monkeypatch.setattr(runner, "is_complete", lambda _: next(answers))

    def must_not_build(
        cfg: RunConfig, inputs: Mapping[str, Path], out: Path
    ) -> dict[str, JsonValue]:
        pytest.fail("must not build")

    monkeypatch.setattr(runner, "_builder", lambda stage: must_not_build)
    result = execute(cfg, "acquire")
    assert result.status == "up to date"
    assert not result.path.with_name(f"{result.path.name}.lock").exists()


def test_the_record_holds_the_commit_read_before_the_build(make_run: MakeRun) -> None:
    cfg = make_run()
    record = provenance.record(cfg, get_stage("acquire"), {}, ("a" * 40, True))
    assert (record.git_commit, record.git_dirty) == ("a" * 40, True)
