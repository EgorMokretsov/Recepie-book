"""Domain events and observers (practice 6, variant 3).

The rating service used to be the only place that knew a rating happened.  Adding an
analytics counter, a notification or an audit record meant editing the service.

A small :class:`EventBus` is the subject of the observer pattern: services publish an
event, observers subscribe to it.  The bus is a service of the application locator, so
every application instance has its own subscribers and tests can add one without touching
production code.  A failing observer is logged and does not break the request: the rating
is already stored, and the API answer must not depend on an optional listener.
"""

from __future__ import annotations

import logging
from typing import Callable

from flask import current_app

logger = logging.getLogger(__name__)

EventHandler = Callable[[str, dict], None]


class EventBus:
    """A per-application subject: event name to a list of observers."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}

    def subscribe(self, event: str, handler: EventHandler) -> None:
        """Add ``handler`` to the observers of ``event``."""
        self._handlers.setdefault(event, []).append(handler)

    def publish(self, event: str, payload: dict) -> None:
        """Call every observer of ``event``; one broken observer does not stop others."""
        for handler in tuple(self._handlers.get(event, ())):
            try:
                handler(event, payload)
            except Exception:  # noqa: BLE001 - an observer must not break the request
                logger.warning("Observer for event %s failed", event, exc_info=True)

    def subscribers(self, event: str) -> tuple[EventHandler, ...]:
        """Observers of ``event`` (diagnostics and tests)."""
        return tuple(self._handlers.get(event, ()))


def log_event(event: str, payload: dict) -> None:
    """Default observer: one structured log line per domain event."""
    logger.info("Domain event %s: %s", event, payload)


def build_event_bus() -> EventBus:
    """Build the event bus of one application and register the default observers."""
    bus = EventBus()
    bus.subscribe("recipe.rated", log_event)
    bus.subscribe("recipe.rating_removed", log_event)
    return bus


def publish(event: str, **payload) -> None:
    """Publish an event through the bus of the current application."""
    bus = current_app.extensions["services"].get("events")
    bus.publish(event, payload)
