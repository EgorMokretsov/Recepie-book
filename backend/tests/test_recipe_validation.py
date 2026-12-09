"""Tests of the recipe input validation chain (practice 6, variant 8)."""

from __future__ import annotations

import pytest

from app.errors import BadRequest
from app.services import recipe_validation as recipe_validation
from app.validation import (
    MAX_COOKING_TIME_MINUTES,
    MAX_RECIPE_NAME_LENGTH,
    MIN_COOKING_TIME_MINUTES,
)

VALID = {
    "name": "Сырники",
    "ingredients": "молоко, сахар",
    "instructions": "Смешать и пожарить.",
    "difficulty_level": "easy",
    "cooking_time_minutes": 30,
}


def test_valid_payload_is_normalized() -> None:
    result = recipe_validation.validate_recipe_payload({**VALID, "name": "  Сырники  "})
    assert result == {**VALID, "name": "Сырники"}


def test_cooking_time_is_optional() -> None:
    payload = {key: value for key, value in VALID.items() if key != "cooking_time_minutes"}
    result = recipe_validation.validate_recipe_payload(payload)
    assert result["cooking_time_minutes"] is None


@pytest.mark.parametrize("field", ["name", "ingredients", "instructions", "difficulty_level"])
def test_every_required_field_reports_itself(field: str) -> None:
    payload = {key: value for key, value in VALID.items() if key != field}
    with pytest.raises(BadRequest, match=f"Field '{field}' is required"):
        recipe_validation.validate_recipe_payload(payload)


def test_the_first_invalid_field_wins() -> None:
    """The order of the old dict literal is preserved: name is checked first."""
    with pytest.raises(BadRequest, match="Field 'name' is required"):
        recipe_validation.validate_recipe_payload({})


def test_name_length_is_checked() -> None:
    payload = {**VALID, "name": "a" * (MAX_RECIPE_NAME_LENGTH + 1)}
    with pytest.raises(BadRequest, match="must be at most"):
        recipe_validation.validate_recipe_payload(payload)


def test_cooking_time_range_is_checked() -> None:
    payload = {**VALID, "cooking_time_minutes": MIN_COOKING_TIME_MINUTES - 1}
    with pytest.raises(BadRequest, match="must be between"):
        recipe_validation.validate_recipe_payload(payload)

    payload = {**VALID, "cooking_time_minutes": MAX_COOKING_TIME_MINUTES + 1}
    with pytest.raises(BadRequest, match="must be between"):
        recipe_validation.validate_recipe_payload(payload)


def test_cooking_time_must_be_an_integer() -> None:
    with pytest.raises(BadRequest, match="must be an integer"):
        recipe_validation.validate_recipe_payload({**VALID, "cooking_time_minutes": "30"})


def test_chain_can_be_extended_without_editing_existing_handlers() -> None:
    """A new rule is one handler plus one element of the chain list."""

    class ExtraHandler(recipe_validation.ValidationHandler):
        def validate(self, payload: dict, result: dict) -> None:
            result["extra"] = "ok"

    chain = recipe_validation.ValidationChain(
        [
            recipe_validation.RequiredTextHandler("name", MAX_RECIPE_NAME_LENGTH),
            ExtraHandler(),
        ]
    )
    assert chain.validate({"name": " x "}) == {"name": "x", "extra": "ok"}


def test_an_empty_chain_returns_an_empty_payload() -> None:
    assert recipe_validation.ValidationChain([]).validate({"name": "x"}) == {}
