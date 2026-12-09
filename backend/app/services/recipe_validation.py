"""Chain of responsibility for the recipe input (practice 6, variant 8).

``recipe_service._validated`` used to call five validators in one dict literal.  The
order of the calls mattered (the first invalid field wins) and adding a rule meant
editing the function in the middle.

Each rule is now a :class:`ValidationHandler`: it validates its own field, writes the
normalized value into the result and passes the request to the next handler.  A handler
may stop the chain by raising ``BadRequest``, which keeps the old error messages and the
old order.  :class:`ValidationChain` links the handlers once and runs them.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from ..validation import (
    MAX_COOKING_TIME_MINUTES,
    MAX_DIFFICULTY_LENGTH,
    MAX_INSTRUCTION_LENGTH,
    MAX_RECIPE_NAME_LENGTH,
    MAX_TEXT_FIELD_LENGTH,
    MIN_COOKING_TIME_MINUTES,
    optional_int_in_range,
    require_string,
)


class ValidationHandler(ABC):
    """One rule of the chain, with an optional next rule."""

    def __init__(self, next_handler: "ValidationHandler | None" = None) -> None:
        self._next = next_handler

    def set_next(self, handler: "ValidationHandler") -> "ValidationHandler":
        """Link the next rule and return it (convenient for building a chain)."""
        self._next = handler
        return handler

    def handle(self, payload: dict, result: dict) -> dict:
        """Validate one field, then delegate to the next handler."""
        self.validate(payload, result)
        if self._next is not None:
            return self._next.handle(payload, result)
        return result

    @abstractmethod
    def validate(self, payload: dict, result: dict) -> None:
        """Validate the rule and write its field into ``result``."""


class RequiredTextHandler(ValidationHandler):
    """A required trimmed string field with a maximum length."""

    def __init__(
        self,
        field: str,
        max_length: int,
        next_handler: "ValidationHandler | None" = None,
    ) -> None:
        super().__init__(next_handler)
        self._field = field
        self._max_length = max_length

    def validate(self, payload: dict, result: dict) -> None:
        result[self._field] = require_string(payload, self._field, max_length=self._max_length)


class OptionalIntRangeHandler(ValidationHandler):
    """An optional integer field inside the given bounds (``None`` when absent)."""

    def __init__(
        self,
        field: str,
        minimum: int,
        maximum: int,
        next_handler: "ValidationHandler | None" = None,
    ) -> None:
        super().__init__(next_handler)
        self._field = field
        self._minimum = minimum
        self._maximum = maximum

    def validate(self, payload: dict, result: dict) -> None:
        result[self._field] = optional_int_in_range(
            payload,
            self._field,
            minimum=self._minimum,
            maximum=self._maximum,
        )


class ValidationChain:
    """A sequence of handlers linked from the first to the last."""

    def __init__(self, handlers: Sequence[ValidationHandler]) -> None:
        self._handlers = list(handlers)
        for current, next_handler in zip(self._handlers, self._handlers[1:]):
            current.set_next(next_handler)
        self._head = self._handlers[0] if self._handlers else None

    def validate(self, payload: dict) -> dict:
        """Run every handler in order and return the normalized payload."""
        if self._head is None:
            return {}
        return self._head.handle(payload, {})


def build_recipe_input_chain() -> ValidationChain:
    """Build the chain of the ``RecipeInput`` schema of ``openapi.yaml``.

    The order is the same as the old dict literal: name, ingredients, instructions,
    difficulty, cooking time.  The first invalid field is the one reported.
    """
    return ValidationChain(
        [
            RequiredTextHandler("name", MAX_RECIPE_NAME_LENGTH),
            RequiredTextHandler("ingredients", MAX_TEXT_FIELD_LENGTH),
            RequiredTextHandler("instructions", MAX_INSTRUCTION_LENGTH),
            RequiredTextHandler("difficulty_level", MAX_DIFFICULTY_LENGTH),
            OptionalIntRangeHandler(
                "cooking_time_minutes",
                MIN_COOKING_TIME_MINUTES,
                MAX_COOKING_TIME_MINUTES,
            ),
        ]
    )


RECIPE_INPUT_CHAIN = build_recipe_input_chain()


def validate_recipe_payload(payload: dict) -> dict:
    """Validate and normalize the body of ``POST/PUT /recipes``."""
    return RECIPE_INPUT_CHAIN.validate(payload)
