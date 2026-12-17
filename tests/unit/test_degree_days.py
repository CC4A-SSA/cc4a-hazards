import numpy as np
import pytest

from cc4a_hazards import degree_days


def _numeric(tmin: np.ndarray, tmax: np.ndarray, base: float, samples: int) -> np.ndarray:
    """Mean over the day of the temperature above the base, sampled on the sine wave."""
    mean, half = (tmax + tmin) / 2, (tmax - tmin) / 2
    angle = 2 * np.pi * (np.arange(samples) + 0.5) / samples
    wave = mean[..., None] + half[..., None] * np.cos(angle)
    out: np.ndarray = np.maximum(wave - base, 0).mean(axis=-1)
    return out


def _grid() -> tuple[np.ndarray, np.ndarray]:
    tmax, spread = np.meshgrid(np.arange(15, 45.01, 0.5), np.arange(0, 20.01, 0.5))
    return tmax - spread, tmax


@pytest.mark.parametrize("base", [8.0, 30.0, 36.0])
def test_the_closed_form_is_the_mean_of_the_sine_wave_above_the_base(base: float) -> None:
    tmin, tmax = _grid()
    np.testing.assert_allclose(
        degree_days.above(tmin, tmax, base), _numeric(tmin, tmax, base, 20000), atol=1e-6
    )


def test_hourly_sampling_gives_nearly_the_same_degree_days() -> None:
    tmin, tmax = _grid()
    hourly = _numeric(tmin, tmax, 30.0, 24)
    np.testing.assert_allclose(degree_days.above(tmin, tmax, 30.0), hourly, atol=0.02)


def test_a_day_wholly_above_or_below_the_base() -> None:
    tmin, tmax = np.array([31.0, 10.0, 30.0]), np.array([37.0, 30.0, 30.0])
    np.testing.assert_allclose(degree_days.above(tmin, tmax, 30.0), [4.0, 0.0, 0.0])


def test_a_day_that_crosses_the_base_counts_only_its_warm_hours() -> None:
    # The mean is at the base: half the day is above it, by half-range / pi on average.
    got = degree_days.above(np.array([20.0]), np.array([40.0]), 30.0)
    np.testing.assert_allclose(got, [10 / np.pi])
    # Far less than the maximum less the base, which would be 2.
    assert 0.3 < float(degree_days.above(np.array([20.0]), np.array([32.0]), 30.0)[0]) < 0.4


def test_degree_days_between_two_bases_are_a_difference() -> None:
    tmin, tmax = _grid()
    mean, half = (tmax + tmin) / 2, (tmax - tmin) / 2
    angle = 2 * np.pi * (np.arange(20000) + 0.5) / 20000
    wave = mean[..., None] + half[..., None] * np.cos(angle)
    capped = (np.clip(wave, 8, 30) - 8).mean(axis=-1)
    between = degree_days.above(tmin, tmax, 8.0) - degree_days.above(tmin, tmax, 30.0)
    np.testing.assert_allclose(between, capped, atol=1e-6)


def test_a_minimum_above_the_maximum_is_a_day_at_its_mean() -> None:
    got = degree_days.above(np.array([33.0, 29.0]), np.array([31.0, 27.0]), 30.0)
    np.testing.assert_allclose(got, [2.0, 0.0])
