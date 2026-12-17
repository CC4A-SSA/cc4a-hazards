import datetime as dt

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from cc4a_hazards.dekads import (
    DEKADS_PER_YEAR,
    days_in_dekad,
    dekad_index,
    dekad_of_year,
    dekad_start,
)

DATES = st.dates(min_value=dt.date(1981, 1, 1), max_value=dt.date(2100, 12, 31))


@pytest.mark.parametrize(
    ("day", "dekad"),
    [
        (dt.date(2021, 1, 1), 1),
        (dt.date(2021, 1, 10), 1),
        (dt.date(2021, 1, 11), 2),
        (dt.date(2021, 1, 31), 3),
        (dt.date(2021, 2, 28), 6),
        (dt.date(2021, 12, 31), 36),
    ],
)
def test_known_dates(day: dt.date, dekad: int) -> None:
    assert dekad_of_year(day) == dekad


def test_last_dekad_lengths() -> None:
    assert days_in_dekad(2021, 3) == 11  # 21-31 January
    assert days_in_dekad(2021, 6) == 8  # 21-28 February
    assert days_in_dekad(2024, 6) == 9  # leap year
    assert days_in_dekad(2021, 12) == 10  # 21-30 April


@given(DATES)
def test_date_falls_inside_its_dekad(day: dt.date) -> None:
    dekad = dekad_of_year(day)
    start = dekad_start(day.year, dekad)
    assert start <= day < start + dt.timedelta(days=days_in_dekad(day.year, dekad))


@given(st.integers(min_value=1981, max_value=2100))
def test_dekads_cover_the_year_exactly(year: int) -> None:
    total = sum(days_in_dekad(year, d) for d in range(1, DEKADS_PER_YEAR + 1))
    assert total == (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days


@given(st.lists(DATES, min_size=1, max_size=50))
def test_vectorised_index_matches_scalar(days: list[dt.date]) -> None:
    got = dekad_index(np.array(days, dtype="datetime64[D]"))
    assert got.tolist() == [dekad_of_year(d) for d in days]


@pytest.mark.parametrize("dekad", [0, 37])
def test_out_of_range_dekad_is_rejected(dekad: int) -> None:
    with pytest.raises(ValueError, match="dekad must be"):
        dekad_start(2021, dekad)
    with pytest.raises(ValueError, match="dekad must be"):
        days_in_dekad(2021, dekad)
