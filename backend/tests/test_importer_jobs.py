"""Tests of the importer jobs and their factory (practice 6, variant 1)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.importer import cli, jobs
from app.importer.pages import PageError

SAMPLE = Path(__file__).with_name("data") / "povarenok_sample.json"


def _args(**overrides) -> SimpleNamespace:
    """Parsed default arguments with the given fields replaced."""
    parsed = cli.build_parser().parse_args([])
    for name, value in overrides.items():
        setattr(parsed, name, value)
    return parsed


def _settings(**values: str) -> Settings:
    return Settings(values)


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"url": ["https://example.test/recipe/1"]}, jobs.UrlParseJob),
        ({"normalize_quantities": True}, jobs.NormalizeQuantitiesJob),
        ({"enrich": True}, jobs.EnrichJob),
        ({"dataset": SAMPLE}, jobs.DatasetImportJob),
        ({}, jobs.DatasetImportJob),
    ],
)
def test_factory_selects_one_job_per_mode(overrides, expected) -> None:
    """The factory maps every mode to exactly one job class, URL has priority."""
    args = _args(**overrides)
    job = jobs.JobFactory(_settings()).create(args)
    assert isinstance(job, expected)
    assert isinstance(jobs.create_job(args, _settings()), expected)


def test_url_job_has_priority_over_other_modes() -> None:
    """A URL parse does not need a database, even when another flag is present."""
    args = _args(url=["https://example.test/recipe/1"], enrich=True)
    assert isinstance(jobs.create_job(args, _settings()), jobs.UrlParseJob)


def test_normalize_without_database_returns_configuration_error() -> None:
    job = jobs.create_job(_args(normalize_quantities=True), _settings())
    assert job.run() == cli.EXIT_CONFIGURATION


def test_enrich_without_database_returns_configuration_error() -> None:
    job = jobs.create_job(_args(enrich=True), _settings())
    assert job.run() == cli.EXIT_CONFIGURATION


def test_dataset_without_database_returns_configuration_error() -> None:
    job = jobs.create_job(_args(dataset=SAMPLE), _settings())
    assert job.run() == cli.EXIT_CONFIGURATION


def test_url_job_parses_every_page(monkeypatch) -> None:
    """The URL job calls the parser once per URL and returns success."""
    calls: list[str] = []

    def fake_fetch(url: str, *, timeout: int) -> str:
        calls.append(url)
        return "<html></html>"

    def fake_parse(html: str, *, source_url: str) -> SimpleNamespace:
        return SimpleNamespace(steps=["step 1"], source_url=source_url)

    monkeypatch.setattr(jobs, "fetch_recipe_page", fake_fetch)
    monkeypatch.setattr(jobs, "parse_recipe_page", fake_parse)
    monkeypatch.setattr(jobs, "page_summary", lambda page: {"url": page.source_url})

    args = _args(url=["https://example.test/a", "https://example.test/b"], delay=0)
    assert jobs.create_job(args, _settings()).run() == cli.EXIT_OK
    assert calls == ["https://example.test/a", "https://example.test/b"]


def test_url_job_reports_a_broken_page(monkeypatch) -> None:
    def fake_fetch(url: str, *, timeout: int) -> str:
        raise PageError("page is not a recipe")

    monkeypatch.setattr(jobs, "fetch_recipe_page", fake_fetch)
    args = _args(url=["https://example.test/broken"], delay=0)
    assert jobs.create_job(args, _settings()).run() == cli.EXIT_FAILED


def test_factory_depends_on_settings_not_globals() -> None:
    """Two factories with different settings do not share the database URL."""
    args = _args(enrich=True)
    empty = jobs.JobFactory(_settings())
    configured = jobs.JobFactory(_settings(DATABASE_URL="postgresql://example/db"))
    assert empty.create(args).settings.database_url == ""
    assert configured.create(args).settings.database_url == "postgresql://example/db"
