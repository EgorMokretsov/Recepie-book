"""Service locator of the application (practice 6, variant 2).

``create_app`` used to put ``db`` and ``rate_limiter`` into ``app.extensions`` and every
consumer read the keys directly.  The locator keeps the same instances but gives them one
typed lookup point: ``get_service(name)``, lazy factories and a test override.

The locator is not a global: one instance belongs to one Flask application, so two test
applications with different settings never share services.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping


class ServiceNotFound(LookupError):
    """The requested service was never registered."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Service '{name}' is not registered")
        self.name = name


class ServiceLocator:
    """A per-application map of ready instances and lazy factories."""

    def __init__(self, services: Mapping[str, Any] | None = None) -> None:
        self._instances: dict[str, Any] = dict(services or {})
        self._factories: dict[str, Callable[[], Any]] = {}

    def register(self, name: str, instance: Any) -> None:
        """Register a ready instance; a duplicate name is a programming error."""
        self._check_free(name)
        self._instances[name] = instance

    def register_factory(self, name: str, factory: Callable[[], Any]) -> None:
        """Register a lazy factory; it is called once on the first lookup."""
        self._check_free(name)
        self._factories[name] = factory

    def override(self, name: str, instance: Any) -> None:
        """Replace a service, mainly for tests."""
        self._instances[name] = instance
        self._factories.pop(name, None)

    def get(self, name: str) -> Any:
        """Return the service, building it lazily when a factory is registered."""
        if name in self._instances:
            return self._instances[name]
        factory = self._factories.get(name)
        if factory is None:
            raise ServiceNotFound(name)
        instance = factory()
        self._instances[name] = instance
        return instance

    def __contains__(self, name: str) -> bool:
        return name in self._instances or name in self._factories

    def names(self) -> tuple[str, ...]:
        """Registered names, useful for diagnostics and tests."""
        return tuple(sorted({*self._instances, *self._factories}))

    def _check_free(self, name: str) -> None:
        if name in self._instances or name in self._factories:
            raise ValueError(f"Service '{name}' is already registered")
