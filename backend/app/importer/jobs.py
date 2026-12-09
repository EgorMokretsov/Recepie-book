"""Importer jobs and the factory that selects one.

The command line interface used to keep four modes inside one ``main``: a URL parse, a
quantity normalisation, an enrichment run and a dataset import.  Every mode repeated the
same checks (``DATABASE_URL``, schema, pool cleanup), and a new mode meant another branch
in the middle of the function.

Each mode is now an :class:`ImporterJob` with one ``run()`` method, and
:class:`JobFactory` maps the parsed arguments to a job.  ``main`` only builds the factory
and asks it for a job, so adding a mode is a new class plus one line in the factory.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import time
from abc import ABC, abstractmethod
from pathlib import Path

from ..config import Settings
from ..db import Database
from ..errors import ApiError
from .constants import (
    DATASET_ENV,
    EXIT_CONFIGURATION,
    EXIT_FAILED,
    EXIT_OK,
)
from .enrich import DEFAULT_LIMIT, EnrichOptions, enrich_recipes, page_summary
from .pages import PageError, fetch_recipe_page, parse_recipe_page
from .povarenok import DatasetError, find_dataset_file, import_dataset
from .quantity import backfill_quantities
from .source import download_dataset

logger = logging.getLogger(__name__)


class ImporterJob(ABC):
    """One mode of the importer with a single entry point."""

    def __init__(self, args: argparse.Namespace, settings: Settings) -> None:
        self.args = args
        self.settings = settings

    @abstractmethod
    def run(self) -> int:
        """Execute the job and return the process exit code."""

    def _open_database(self, *, ensure_schema: bool) -> Database:
        """Create the short-lived database pool of a command line run."""
        database = Database(self.settings.database_url, pool_min=1, pool_max=2)
        if ensure_schema and self.settings.auto_init_schema:
            _ensure_schema(database)
        return database


class UrlParseJob(ImporterJob):
    """Parse the pages given with ``--url`` and log what the parser found (no database)."""

    def run(self) -> int:
        for url in self.args.url:
            try:
                page = parse_recipe_page(
                    fetch_recipe_page(url, timeout=self.args.timeout), source_url=url
                )
            except PageError as exc:
                logger.error("%s", exc)
                return EXIT_FAILED
            logger.info("%s", json.dumps(page_summary(page), ensure_ascii=False, sort_keys=True))
            for number, step in enumerate(page.steps, start=1):
                logger.info("  %s. %s", number, step.replace("\n", " "))
            if self.args.delay > 0 and url != self.args.url[-1]:
                time.sleep(self.args.delay)
        return EXIT_OK


class NormalizeQuantitiesJob(ImporterJob):
    """Re-normalise the quantities of the already imported ingredient rows."""

    def run(self) -> int:
        if not self.settings.database_url:
            logger.error("DATABASE_URL is not configured; cannot normalize quantities")
            return EXIT_CONFIGURATION
        database = self._open_database(ensure_schema=False)
        try:
            updated = backfill_quantities(database)
        finally:
            database.reset_pool()
        logger.info("Normalized quantities: %s ingredient row(s)", updated)
        return EXIT_OK


class EnrichJob(ImporterJob):
    """Enrich imported recipes with the pages of their source site."""

    def run(self) -> int:
        if not self.settings.database_url:
            logger.error("DATABASE_URL is not configured; --url parses pages without a database")
            return EXIT_CONFIGURATION
        database = self._open_database(ensure_schema=True)
        try:
            stats = enrich_recipes(
                database,
                EnrichOptions(
                    # --limit accepts only positive integers; use the default when omitted.
                    limit=self.args.limit or DEFAULT_LIMIT,
                    delay=self.args.delay,
                    force=self.args.force,
                    refresh=self.args.refresh,
                    cache_dir=self.args.pages_dir,
                    timeout=self.args.timeout,
                    dry_run=self.args.dry_run,
                ),
            )
        finally:
            database.reset_pool()
        logger.info(
            "Enrichment finished: %s",
            json.dumps(stats.as_dict(), ensure_ascii=False, sort_keys=True),
        )
        if stats.stopped:
            logger.error("Enrichment stopped early: %s", stats.stopped)
            return EXIT_FAILED
        return EXIT_OK


class DatasetImportJob(ImporterJob):
    """Download or read the dataset and import its recipes into the database."""

    def run(self) -> int:
        database: Database | None = None
        try:
            dataset = self._resolve_dataset()
            logger.info("Dataset: %s", dataset)
            if not self.args.dry_run:
                if not self.settings.database_url:
                    logger.error(
                        "DATABASE_URL is not configured; use --dry-run to only parse the dataset"
                    )
                    return EXIT_CONFIGURATION
                database = self._open_database(ensure_schema=True)

            stats = import_dataset(
                database,
                dataset,
                limit=self.args.limit,
                batch_size=self.args.batch_size,
                dry_run=self.args.dry_run,
            )
        except DatasetError as exc:
            logger.error("Import failed: %s", exc)
            return EXIT_FAILED
        finally:
            if database is not None:
                database.reset_pool()

        logger.info(
            "Import finished: %s", json.dumps(stats.as_dict(), ensure_ascii=False, sort_keys=True)
        )
        return EXIT_OK

    def _resolve_dataset(self) -> Path:
        """Find the dataset file: ``--download``, ``--dataset`` or ``POVARENOK_DATASET``."""
        if self.args.download:
            return download_dataset(self.args.destination, timeout=self.args.timeout)

        raw = self.args.dataset or os.environ.get(DATASET_ENV, "")
        if not str(raw).strip():
            raise DatasetError(
                f"Dataset is not specified: pass --dataset PATH, --download or set {DATASET_ENV}"
            )
        path = Path(raw)
        if path.is_dir():
            return find_dataset_file(path)
        if not path.is_file():
            raise DatasetError(f"Dataset file not found: {path}")
        return path


class JobFactory:
    """Build the importer job that matches the parsed command line arguments."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create(self, args: argparse.Namespace) -> ImporterJob:
        """Return the job for ``args``; the order of checks is the CLI priority."""
        if args.url:
            return UrlParseJob(args, self._settings)
        if args.normalize_quantities:
            return NormalizeQuantitiesJob(args, self._settings)
        if args.enrich:
            return EnrichJob(args, self._settings)
        return DatasetImportJob(args, self._settings)


def create_job(args: argparse.Namespace, settings: Settings) -> ImporterJob:
    """Shortcut for :meth:`JobFactory.create` used by tests and callers."""
    return JobFactory(settings).create(args)


def _ensure_schema(database: Database) -> None:
    """Apply ``app/schema.sql`` like the application does; a database error is not fatal."""
    try:
        database.ensure_schema()
    except ApiError as exc:
        logger.warning("Schema initialization skipped: %s", exc.message)
