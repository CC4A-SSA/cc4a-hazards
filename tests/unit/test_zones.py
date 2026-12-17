import numpy as np
import pytest

from cc4a_hazards import zones
from cc4a_hazards.zones import NO_ZONE, dekad_mean_lengths, per_dekad_of_year, warmth_band


def test_dekad_lengths_average_over_the_climate_years() -> None:
    lengths = dekad_mean_lengths(1991, 2020)
    assert lengths.shape == (36,)
    assert lengths[5] == pytest.approx(8 + 8 / 30)  # third of February: eight leap years
    assert lengths.sum() == pytest.approx(365 + 8 / 30)
    assert (lengths[[0, 1, 2]] == [10, 10, 11]).all()


def test_a_band_includes_its_upper_limit() -> None:
    t = np.array([14.0, 15.0, 15.01, 20.0, 20.5, 25.0, 25.01, np.nan])
    assert warmth_band(t).tolist() == [1, 1, 2, 2, 3, 3, 4, NO_ZONE]


def test_the_daily_mean_of_a_dekad_pools_the_years() -> None:
    total = np.zeros((72, 2))
    days = np.zeros((72, 2))
    total[[0, 36], 0] = [100.0, 300.0]
    days[[0, 36], 0] = [10.0, 10.0]
    rate = per_dekad_of_year(total, days)
    assert rate.shape == (36, 2)
    assert rate[0, 0] == 20.0
    assert np.isnan(rate[0, 1])  # no valid day in any year
    with pytest.raises(ValueError, match="whole years"):
        per_dekad_of_year(total[:40], days[:40])


def test_the_definition_is_the_one_the_zones_work_uses() -> None:
    assert zones.WARMTH_BANDS_C == (15.0, 20.0, 25.0)
    assert zones.WARMTH_BASE_C == 0.0
    assert zones.YEAR_DAYS == 365.25
    assert zones.CLIMATE_YEARS == (1991, 2020)
