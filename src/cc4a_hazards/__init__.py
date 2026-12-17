"""Observed climate-hazard pipeline for the CC4A adaptation baseline."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cc4a-hazards")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]
