"""Errors a stage can raise, each with its own exit status on the command line."""

from __future__ import annotations


class StageNotBuiltError(RuntimeError):
    """The stage has no code yet."""


class MissingInputError(RuntimeError):
    """A stage this one reads has not been run for these settings."""


class CheckFailedError(RuntimeError):
    """The data failed a check. Nothing was written to the final location."""
