"""Shared constants of the importer command line interface and its jobs."""

from __future__ import annotations

from pathlib import Path

DATASET_ENV = "POVARENOK_DATASET"
DEFAULT_DESTINATION = Path("data/povarenok")

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_CONFIGURATION = 2
