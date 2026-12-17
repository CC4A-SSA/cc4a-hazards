import numpy as np
import pytest

from cc4a_hazards.grid import Grid


def test_from_bbox_on_lattice_keeps_the_box() -> None:
    g = Grid.from_bbox(33.5, -5.0, 42.0, 5.5, 0.05)
    assert (g.west, g.south, g.east, g.north) == (33.5, -5.0, 42.0, 5.5)
    assert g.shape == (210, 170)


def test_from_bbox_snaps_outward() -> None:
    g = Grid.from_bbox(33.51, -4.99, 41.99, 5.49, 0.05)
    assert (g.west, g.south, g.east, g.north) == (33.5, -5.0, 42.0, 5.5)


def test_cell_centres_match_the_source_cubes() -> None:
    # CHIRPS v3 cell centres sit at ...-179.975, -179.925...; rows run north to south.
    g = Grid.from_bbox(-180.0, 59.9, -179.9, 60.0, 0.05)
    np.testing.assert_allclose(g.lons(), [-179.975, -179.925])
    np.testing.assert_allclose(g.lats(), [59.975, 59.925])


def test_alignment() -> None:
    a = Grid.from_bbox(33.5, -5.0, 42.0, 5.5, 0.05)
    b = Grid.from_bbox(-26.0, -35.0, 64.0, 38.0, 0.05)
    shifted = Grid(res=0.05, west=33.52, north=5.5, ncols=10, nrows=10)
    coarse = Grid.from_bbox(33.5, -5.0, 42.0, 5.5, 0.25)
    assert a.is_aligned_with(b)
    assert b.is_aligned_with(a)
    assert not a.is_aligned_with(shifted)
    assert not a.is_aligned_with(coarse)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"res": 0.0, "west": 0.0, "north": 0.0, "ncols": 1, "nrows": 1},
        {"res": 0.05, "west": 0.0, "north": 0.0, "ncols": 0, "nrows": 1},
    ],
)
def test_invalid_grid_is_rejected(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="must"):
        Grid(**kwargs)  # type: ignore[arg-type]


def test_invalid_bbox_is_rejected() -> None:
    with pytest.raises(ValueError, match="west < east"):
        Grid.from_bbox(10.0, 0.0, 5.0, 1.0, 0.05)
