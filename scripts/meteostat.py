"""Read monthly station data from Meteostat for the station checks.

Meteostat gathers station data from public archives and republishes it under CC BY 4.0,
with the origin of every value in a column beside it. Its daily maxima for Africa come
from the same NOAA archives as ``gsod.py`` reads, so they add little. What it adds is
the monthly mean of the daily maximum from CLIMAT reports: the monthly summaries that
national meteorological services send to the World Meteorological Organization. Those
are means of the maximum thermometer, not maxima worked out from hourly reports.

Everything is fetched over HTTPS when a check runs and kept in memory only.
"""

from __future__ import annotations

import csv
import gzip
import sqlite3
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

STATIONS = "https://data.meteostat.net/stations.db"
MONTHLY = "https://data.meteostat.net/monthly/{station}.csv.gz"
AGENT = {"User-Agent": "data-pipeline/1.0"}
CLIMAT = "climat"
NOT_FOUND = 404
TRIES = 4

# ISO country codes, as Meteostat uses them, with the names and regions of ``gsod.py``.
COUNTRIES: dict[str, tuple[str, str]] = {
    "BJ": ("Benin", "West"),
    "BF": ("Burkina Faso", "West"),
    "CV": ("Cabo Verde", "West"),
    "CI": ("Cote d'Ivoire", "West"),
    "GM": ("Gambia", "West"),
    "GH": ("Ghana", "West"),
    "GN": ("Guinea", "West"),
    "GW": ("Guinea-Bissau", "West"),
    "LR": ("Liberia", "West"),
    "ML": ("Mali", "West"),
    "MR": ("Mauritania", "West"),
    "NE": ("Niger", "West"),
    "NG": ("Nigeria", "West"),
    "SN": ("Senegal", "West"),
    "SL": ("Sierra Leone", "West"),
    "TG": ("Togo", "West"),
    "AO": ("Angola", "Central"),
    "CM": ("Cameroon", "Central"),
    "CF": ("Central African Republic", "Central"),
    "TD": ("Chad", "Central"),
    "CG": ("Congo", "Central"),
    "CD": ("DR Congo", "Central"),
    "GQ": ("Equatorial Guinea", "Central"),
    "GA": ("Gabon", "Central"),
    "ST": ("Sao Tome and Principe", "Central"),
    "BI": ("Burundi", "East"),
    "KM": ("Comoros", "East"),
    "DJ": ("Djibouti", "East"),
    "ER": ("Eritrea", "East"),
    "ET": ("Ethiopia", "East"),
    "KE": ("Kenya", "East"),
    "MG": ("Madagascar", "East"),
    "MW": ("Malawi", "East"),
    "MU": ("Mauritius", "East"),
    "MZ": ("Mozambique", "East"),
    "RW": ("Rwanda", "East"),
    "SC": ("Seychelles", "East"),
    "SO": ("Somalia", "East"),
    "SS": ("South Sudan", "East"),
    "SD": ("Sudan", "East"),
    "TZ": ("Tanzania", "East"),
    "UG": ("Uganda", "East"),
    "ZM": ("Zambia", "East"),
    "ZW": ("Zimbabwe", "East"),
    "BW": ("Botswana", "Southern"),
    "LS": ("Lesotho", "Southern"),
    "NA": ("Namibia", "Southern"),
    "ZA": ("South Africa", "Southern"),
    "SZ": ("Eswatini", "Southern"),
}


@dataclass
class MonthlyStation:
    """One station and, once fetched, its monthly mean maxima from CLIMAT reports."""

    code: str
    name: str
    country: str
    region: str
    lat: float
    lon: float
    height: float
    usaf: str
    months: list[np.datetime64] = field(default_factory=list)
    tmax: list[float] = field(default_factory=list)
    tmin_months: list[np.datetime64] = field(default_factory=list)
    tmin: list[float] = field(default_factory=list)


def _get(url: str) -> bytes | None:
    """Fetch a file. ``None`` if the server has no such file."""
    for attempt in range(1, TRIES + 1):
        request = urllib.request.Request(url, headers=AGENT)
        try:
            with urllib.request.urlopen(request, timeout=120) as reply:
                return bytes(reply.read())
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


def african_stations() -> list[MonthlyStation]:
    """Return the stations of sub-Saharan Africa in Meteostat's station list.

    ``usaf`` is the station's number in NOAA's list where Meteostat records one, so that
    the same station can be recognised in ``gsod.py``.
    """
    blob = _get(STATIONS)
    if blob is None:
        raise RuntimeError(f"no station list at {STATIONS}")
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "stations.db"
        path.write_bytes(blob)
        with sqlite3.connect(path) as db:
            marks = ",".join("?" * len(COUNTRIES))
            rows = db.execute(
                "select s.id, coalesce(n.name, s.id), s.country, s.latitude, s.longitude, "
                "s.elevation, coalesce(u.value, '') from stations s "
                "left join names n on n.station = s.id and n.language = 'en' "
                "left join identifiers u on u.station = s.id and u.key = 'usaf' "
                f"where s.country in ({marks})",
                list(COUNTRIES),
            ).fetchall()
    found = []
    for code, name, country, lat, lon, height, usaf in rows:
        if lat is None or lon is None:
            continue
        label, region = COUNTRIES[country]
        height = float(height) if height is not None else float("nan")
        found.append(MonthlyStation(code, name, label, region, lat, lon, height, usaf))
    return found


def fetch(station: MonthlyStation, first_year: int, last_year: int) -> MonthlyStation:
    """Fill in a station's monthly mean maxima that come from CLIMAT reports alone."""
    blob = _get(MONTHLY.format(station=station.code))
    if blob is None:
        return station
    for row in csv.DictReader(gzip.decompress(blob).decode("utf-8").splitlines()):
        if not row.get("tmax") or row.get("tmax_source") != CLIMAT:
            continue
        if not first_year <= int(row["year"]) <= last_year:
            continue
        station.months.append(np.datetime64(f"{row['year']}-{int(row['month']):02d}", "M"))
        station.tmax.append(float(row["tmax"]))
    return station


def fetch_tmin(station: MonthlyStation, first_year: int, last_year: int) -> MonthlyStation:
    """Fill in a station's monthly mean minima that come from CLIMAT reports alone."""
    blob = _get(MONTHLY.format(station=station.code))
    if blob is None:
        return station
    for row in csv.DictReader(gzip.decompress(blob).decode("utf-8").splitlines()):
        if not row.get("tmin") or row.get("tmin_source") != CLIMAT:
            continue
        if not first_year <= int(row["year"]) <= last_year:
            continue
        station.tmin_months.append(np.datetime64(f"{row['year']}-{int(row['month']):02d}", "M"))
        station.tmin.append(float(row["tmin"]))
    return station
