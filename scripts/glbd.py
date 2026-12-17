"""Read the GLBD-FED station dataset for the station checks.

GLBD-FED (Yang et al. 2026) rebuilds daily maximum, mean and minimum temperature from
the sub-daily reports in NOAA's Integrated Surface Database, for one fixed 24-hour
window per day, and corrects mis-recorded values. It was made because the daily maxima
of NOAA's Global Surface Summary of the Day, which ``gsod.py`` reads, are not defined
the same way everywhere: where a day's reports straddle midnight UTC a maximum can be
counted on two days, which makes that archive read too warm, most of all in southern
Africa.

The dataset is on Zenodo under CC BY 4.0: https://doi.org/10.5281/zenodo.17895292
Download the two archives of maximum temperature that cover the years wanted
(``GLBD-FED_tmax_2010-2019.tar``, ``GLBD-FED_tmax_2020-2024.tar``), unpack them, and
unpack each year inside them into one directory. That directory then holds one folder
per year with one text file per day. Nothing from it is kept in this repository.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from gsod import Station

CREDIBLE = "0"
REPORTED = "#"


def fill(stations: list[Station], directory: Path, years: range) -> list[Station]:
    """Fill in the daily maxima of the stations given, from an unpacked copy of the dataset.

    A value is kept if the dataset marks it as credible. ``explicit`` is True where the
    value comes from maxima the station reported over 12 or 24 hours, and False where
    it was taken from hourly temperatures. The station's position and height are taken
    from the dataset, which gives them to three decimals.

    Parameters
    ----------
    stations
        The stations wanted, as ``gsod.african_stations`` returns them. The dataset
        uses the same station numbers.
    directory
        The directory holding one folder per year.
    years
        The years to read.

    Returns
    -------
    list
        The same stations, those with at least one day.
    """
    by_code = {station.code: station for station in stations}
    for year in years:
        for path in sorted((directory / str(year)).glob("*.txt")):
            day = np.datetime64(path.stem, "D")
            # A few older files hold a stray byte that is not UTF-8; it is never in a value.
            with path.open(encoding="utf-8", errors="replace") as handle:
                next(handle)
                for line in handle:
                    station = by_code.get(line[:11])
                    if station is None:
                        continue
                    _, lat, lon, height, value, _, quality, method = (
                        part.strip() for part in line.split(",")[:8]
                    )
                    if quality != CREDIBLE or float(value) <= -9999:
                        continue
                    if float(lat) > -9999 and float(lon) > -9999:
                        station.lat, station.lon = float(lat), float(lon)
                    if float(height) > -9999:
                        station.height = float(height)
                    station.days.append(day)
                    station.tmax.append(float(value))
                    station.explicit.append(method == REPORTED)
    return [station for station in stations if station.days]
