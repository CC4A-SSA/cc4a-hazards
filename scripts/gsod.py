"""Read NOAA's Global Surface Summary of the Day (GSOD) for the station checks.

Everything is fetched over HTTPS when a check runs and kept in memory only. No station
data is written to this repository.

- The station list is the Integrated Surface Database history file.
- Daily values are one CSV per station and year.
"""

from __future__ import annotations

import csv
import io
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

import numpy as np

HISTORY = "https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv"
DAILY = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/{station}.csv"
AGENT = {"User-Agent": "data-pipeline/1.0"}
MISSING = 9999.9
NOT_FOUND = 404
TRIES = 4

# Country codes as the history file gives them for stations in Africa. It mostly uses
# FIPS codes, with a few stations under ISO codes, so some countries appear twice.
COUNTRIES: dict[str, tuple[str, str]] = {
    "BN": ("Benin", "West"),
    "BJ": ("Benin", "West"),
    "UV": ("Burkina Faso", "West"),
    "CV": ("Cabo Verde", "West"),
    "IV": ("Cote d'Ivoire", "West"),
    "GA": ("Gambia", "West"),
    "GH": ("Ghana", "West"),
    "GV": ("Guinea", "West"),
    "GN": ("Guinea", "West"),
    "PU": ("Guinea-Bissau", "West"),
    "LI": ("Liberia", "West"),
    "ML": ("Mali", "West"),
    "MR": ("Mauritania", "West"),
    "NG": ("Niger", "West"),
    "NE": ("Niger", "West"),
    "NI": ("Nigeria", "West"),
    "SG": ("Senegal", "West"),
    "SN": ("Senegal", "West"),
    "SL": ("Sierra Leone", "West"),
    "TO": ("Togo", "West"),
    "AO": ("Angola", "Central"),
    "CM": ("Cameroon", "Central"),
    "CT": ("Central African Republic", "Central"),
    "CD": ("Chad", "Central"),
    "CF": ("Congo", "Central"),
    "CG": ("DR Congo", "Central"),
    "EK": ("Equatorial Guinea", "Central"),
    "GB": ("Gabon", "Central"),
    "TP": ("Sao Tome and Principe", "Central"),
    "BY": ("Burundi", "East"),
    "CN": ("Comoros", "East"),
    "DJ": ("Djibouti", "East"),
    "ER": ("Eritrea", "East"),
    "ET": ("Ethiopia", "East"),
    "KE": ("Kenya", "East"),
    "MA": ("Madagascar", "East"),
    "MI": ("Malawi", "East"),
    "MP": ("Mauritius", "East"),
    "MZ": ("Mozambique", "East"),
    "RW": ("Rwanda", "East"),
    "SE": ("Seychelles", "East"),
    "SO": ("Somalia", "East"),
    "OD": ("South Sudan", "East"),
    "SU": ("Sudan", "East"),
    "TZ": ("Tanzania", "East"),
    "UG": ("Uganda", "East"),
    "ZA": ("Zambia", "East"),
    "ZM": ("Zambia", "East"),
    "ZI": ("Zimbabwe", "East"),
    "BC": ("Botswana", "Southern"),
    "LT": ("Lesotho", "Southern"),
    "WA": ("Namibia", "Southern"),
    "SF": ("South Africa", "Southern"),
    "WZ": ("Eswatini", "Southern"),
}
# The same codes mean other countries elsewhere, so a station must also lie in this box.
AFRICA = (-26.0, -36.0, 60.0, 28.0)  # west, south, east, north


@dataclass
class Station:
    """One station and, once fetched, its daily maxima."""

    code: str
    name: str
    country: str
    region: str
    lat: float
    lon: float
    height: float
    days: list[np.datetime64]
    tmax: list[float]
    explicit: list[bool]


def _get(url: str) -> str | None:
    """Fetch a text file. ``None`` if the server has no such file."""
    for attempt in range(1, TRIES + 1):
        request = urllib.request.Request(url, headers=AGENT)
        try:
            with urllib.request.urlopen(request, timeout=90) as reply:
                return str(reply.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as err:
            if err.code == NOT_FOUND:
                return None
            if attempt == TRIES:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == TRIES:
                raise
        time.sleep(2.0**attempt)
    return None


def african_stations(first_year: int, last_year: int) -> list[Station]:
    """Return the stations of sub-Saharan Africa that the history file lists as active.

    A station is kept if its country code is in :data:`COUNTRIES`, it lies inside
    :data:`AFRICA`, and its period of record overlaps the years asked for.
    """
    text = _get(HISTORY)
    if text is None:
        raise RuntimeError(f"no station list at {HISTORY}")
    west, south, east, north = AFRICA
    found = []
    for row in csv.DictReader(io.StringIO(text)):
        if row["CTRY"] not in COUNTRIES or not row["LAT"] or not row["LON"]:
            continue
        lat, lon = float(row["LAT"]), float(row["LON"])
        if not (south <= lat <= north and west <= lon <= east) or (lat == 0 and lon == 0):
            continue
        if row["END"][:4] < str(first_year) or row["BEGIN"][:4] > str(last_year):
            continue
        country, region = COUNTRIES[row["CTRY"]]
        height = float(row["ELEV(M)"]) if row["ELEV(M)"] else float("nan")
        found.append(
            Station(
                f"{row['USAF']}{row['WBAN']}",
                row["STATION NAME"].title(),
                country,
                region,
                lat,
                lon,
                height,
                [],
                [],
                [],
            )
        )
    return found


def fetch(station: Station, years: range) -> Station:
    """Fill in a station's daily maxima for the years given, in degC.

    A day is kept if the file has a maximum for it. A maximum marked ``*`` was not
    reported as one but taken from the day's hourly reports; ``explicit`` is False for
    those. Where the file gives a position and height, they replace the ones the
    station came with.
    """
    for year in years:
        text = _get(DAILY.format(year=year, station=station.code))
        if text is None:
            continue
        for row in csv.DictReader(io.StringIO(text)):
            value = float(row["MAX"])
            if value >= MISSING:
                continue
            if row["LATITUDE"] and row["LONGITUDE"]:
                station.lat, station.lon = float(row["LATITUDE"]), float(row["LONGITUDE"])
            if row["ELEVATION"]:
                station.height = float(row["ELEVATION"])
            station.days.append(np.datetime64(row["DATE"], "D"))
            station.tmax.append((value - 32) * 5 / 9)
            station.explicit.append(row["MAX_ATTRIBUTES"].strip() != "*")
    return station
