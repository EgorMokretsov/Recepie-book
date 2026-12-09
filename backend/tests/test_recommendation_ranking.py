"""Tests of the ranking strategies (practice 6, variant 4)."""

from __future__ import annotations

from typing import Sequence

import pytest

from app.config import Settings
from app.services import ranking

CANDIDATES = [
    {"id": 1, "ingredients": "молоко, мука, сахар"},
    {"id": 2, "ingredients": "яйца, сыр"},
]


def _settings(**values: str) -> Settings:
    return Settings(values)


def test_keyword_ranking_counts_the_share_of_products() -> None:
    scores = ranking.KeywordRanking().score(CANDIDATES, ["молоко", "яйца"], [])
    assert scores == [0.5, 0.5]


def test_keyword_ranking_adds_the_preference_bonus() -> None:
    scores = ranking.KeywordRanking().score(CANDIDATES, ["молоко", "яйца"], ["сахар"])
    assert scores == [0.5 + ranking.PREFERENCE_BONUS, 0.5]


def test_keyword_ranking_without_products_is_zero() -> None:
    assert ranking.KeywordRanking().score(CANDIDATES, [], ["сахар"]) == [0.0, 0.0]


def test_rating_bonus_is_added_only_to_liked_recipes() -> None:
    strategy = ranking.RatingBonusRanking(ranking.KeywordRanking(), {2})
    scores = strategy.score(CANDIDATES, ["молоко", "яйца"], [])
    assert scores == [0.5, 0.5 + ranking.RATING_BONUS]


def test_fallback_uses_keyword_scores_on_model_error() -> None:
    class Broken:
        def score(
            self,
            candidates: Sequence[dict],
            product_names: Sequence[str],
            preferences: Sequence[str],
        ) -> list[float]:
            raise ValueError("broken model")

    strategy = ranking.FallbackRanking(Broken(), ranking.KeywordRanking())
    assert strategy.score(CANDIDATES, ["молоко"], []) == [1.0, 0.0]


def test_strategy_for_returns_keyword_chain_when_embeddings_disabled() -> None:
    strategy = ranking.strategy_for(_settings(EMBEDDINGS_ENABLED="false"), {2})
    assert strategy.score(CANDIDATES, ["молоко"], []) == [1.0, ranking.RATING_BONUS]


def test_strategy_for_uses_semantic_scores_when_available(monkeypatch) -> None:
    monkeypatch.setattr(ranking.embeddings, "is_available", lambda: True)
    monkeypatch.setattr(
        ranking.embeddings,
        "encode",
        lambda texts, model_name: [[1.0] for _ in texts],
    )
    monkeypatch.setattr(
        ranking.embeddings,
        "cosine_similarity",
        lambda query, candidates: [0.5 for _ in candidates],
    )

    strategy = ranking.strategy_for(_settings(EMBEDDINGS_ENABLED="true"))
    assert strategy.score(CANDIDATES, ["молоко"], []) == [0.5, 0.5]


def test_strategy_for_falls_back_when_the_model_breaks(monkeypatch) -> None:
    monkeypatch.setattr(ranking.embeddings, "is_available", lambda: True)

    def broken_encode(texts, model_name):
        raise ValueError("cannot encode")

    monkeypatch.setattr(ranking.embeddings, "encode", broken_encode)

    strategy = ranking.strategy_for(_settings(EMBEDDINGS_ENABLED="true"))
    assert strategy.score(CANDIDATES, ["молоко"], []) == [1.0, 0.0]


@pytest.mark.parametrize("preferences", [[], ["сахар"]])
def test_scores_always_have_one_value_per_candidate(preferences: list[str]) -> None:
    scores = ranking.KeywordRanking().score(CANDIDATES, ["молоко", "яйца"], preferences)
    assert len(scores) == len(CANDIDATES)
