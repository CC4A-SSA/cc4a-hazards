import os
from collections.abc import Callable
from pathlib import Path

import pytest

from cc4a_hazards import crops
from cc4a_hazards.config import DATA_ROOT_ENV, RunConfig
from tests import synthetic

REPO = Path(__file__).resolve().parents[1]

MakeRun = Callable[..., RunConfig]


def _find_crop_table() -> Path | None:
    """Find the Concern (2017) crop table before any test hides the data root.

    Looked for at ``CC4A_HAZARDS_CROP_TABLE``, then under ``reference/`` in
    ``CC4A_HAZARDS_DATA``, then in the repository's own ``data/`` (git-ignored).
    """
    candidates = [os.environ.get(crops.TABLE_ENV)]
    if os.environ.get(DATA_ROOT_ENV):
        candidates.append(str(Path(os.environ[DATA_ROOT_ENV]) / "reference" / crops.TABLE))
    candidates.append(str(REPO / "data" / "reference" / crops.TABLE))
    return next((Path(c) for c in candidates if c and Path(c).is_file()), None)


CROP_TABLE = _find_crop_table()
NO_CROP_TABLE = (
    "needs the Concern Worldwide (2017) crop temperature table, which is not in this "
    "repository (docs/data/crop-temperature-thresholds.md)"
)


def pytest_runtest_setup(item: pytest.Item) -> None:
    if item.get_closest_marker("crop_table") and CROP_TABLE is None:
        pytest.skip(NO_CROP_TABLE)


@pytest.fixture(autouse=True)
def _no_data_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never let a test see the machine's real data root, so nothing is written there.

    The crop temperature table, read-only, stays visible where one was found.
    """
    monkeypatch.delenv(DATA_ROOT_ENV, raising=False)
    if CROP_TABLE is None:
        monkeypatch.delenv(crops.TABLE_ENV, raising=False)
    else:
        monkeypatch.setenv(crops.TABLE_ENV, str(CROP_TABLE))


@pytest.fixture
def kenya_run() -> Path:
    return REPO / "runs" / "kenya-smoke.yaml"


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the pipeline's data root at an empty temporary directory."""
    root = tmp_path / "data"
    root.mkdir()
    monkeypatch.setenv(DATA_ROOT_ENV, str(root))
    return root


@pytest.fixture
def make_run(tmp_path: Path, data_dir: Path) -> MakeRun:
    """Write synthetic sources and return run settings that read them.

    Pass ``rainfall=`` or ``tmax=`` to supply a source of your own, and any
    run setting as a keyword to change it.
    """

    def make(
        rainfall: synthetic.SourceSpec | None = None,
        tmax: synthetic.SourceSpec | None = None,
        **changes: object,
    ) -> RunConfig:
        hub = tmp_path / "hub"
        hub.mkdir(exist_ok=True)
        synthetic.write_source(hub / "rainfall.zarr", rainfall or synthetic.rainfall_spec())
        synthetic.write_source(hub / "tmax.zarr", tmax or synthetic.tmax_spec())
        return RunConfig.model_validate(synthetic.run_settings(hub, **changes))

    return make
