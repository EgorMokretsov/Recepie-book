"""Accessors for the objects bound to the current application.

They live outside ``app/__init__.py`` so the API layer can import them without
creating a circular import with the application factory.  The objects themselves are
kept in the per-application service locator (``app/locator.py``), so an accessor is a
lookup by name rather than a direct read of ``app.extensions``.
"""

from __future__ import annotations

from flask import Flask, current_app

from .config import Settings
from .db import Database


def get_service(name: str, app: Flask | None = None):
    """Return a service of the given (or current) application by name."""
    target = app or current_app
    return target.extensions["services"].get(name)


def get_db(app: Flask | None = None) -> Database:
    """Return the database facade of the given (or current) application."""
    return get_service("db", app)


def get_settings() -> Settings:
    """Return the settings of the current application."""
    return get_service("settings")
