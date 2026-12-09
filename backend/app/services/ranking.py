"""Ranking strategies of the baseline recommendation service (practice 6, variant 4).

The service used to choose an algorithm inside one function: a branch on
``settings.embeddings_enabled``, a second branch on ``embeddings.is_available()`` and a
third one inside a ``try``.  Adding a ranking algorithm meant editing the service.

Now every algorithm is a :class:`RankingStrategy` with one ``score()`` method:

* :class:`KeywordRanking` – share of the fridge products found in the ingredient text;
* :class:`SemanticRanking` – cosine similarity of the SBERT embeddings;
* :class:`FallbackRanking` – semantic scoring with a keyword fallback on any model error;
* :class:`RatingBonusRanking` – decorator adding the bonus for liked recipes.

:func:`strategy_for` wires them in the same order as before, so the API behaviour does not
change; only the place of the choice moves out of the service.
"""

from __future__ import annotations

import logging
from typing import Protocol, Sequence

from .. import embeddings
from ..config import Settings
from ..validation import has_any_term

logger = logging.getLogger(__name__)

PREFERENCE_BONUS = 0.2
RATING_BONUS = 0.3
EMBEDDING_ERRORS = (ImportError, OSError, RuntimeError, ValueError)


class RankingStrategy(Protocol):
    """One way to turn candidate recipes into scores."""

    def score(
        self,
        candidates: Sequence[dict],
        product_names: Sequence[str],
        preferences: Sequence[str],
    ) -> list[float]:
        """Return one score per candidate, in the input order."""


class KeywordRanking:
    """Baseline scoring: the share of fridge products mentioned in the recipe."""

    def score(
        self,
        candidates: Sequence[dict],
        product_names: Sequence[str],
        preferences: Sequence[str],
    ) -> list[float]:
        if not product_names:
            return [0.0 for _ in candidates]
        return [_keyword_score(row, product_names, preferences) for row in candidates]


class SemanticRanking:
    """SBERT scoring: cosine similarity between the fridge profile and the recipe."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def score(
        self,
        candidates: Sequence[dict],
        product_names: Sequence[str],
        preferences: Sequence[str],
    ) -> list[float]:
        query_text = ", ".join([*product_names, *preferences])
        texts = [query_text] + [str(row.get("ingredients") or "") for row in candidates]
        vectors = embeddings.encode(texts, self._settings.embedding_model)
        similarities = embeddings.cosine_similarity(vectors[0], vectors[1:])
        return [
            similarity
            + (
                PREFERENCE_BONUS
                if has_any_term(str(row.get("ingredients") or ""), preferences)
                else 0.0
            )
            for row, similarity in zip(candidates, similarities)
        ]


class FallbackRanking:
    """Try the primary strategy; on a model error use the fallback one."""

    def __init__(self, primary: RankingStrategy, fallback: RankingStrategy) -> None:
        self._primary = primary
        self._fallback = fallback

    def score(
        self,
        candidates: Sequence[dict],
        product_names: Sequence[str],
        preferences: Sequence[str],
    ) -> list[float]:
        try:
            return self._primary.score(candidates, product_names, preferences)
        except EMBEDDING_ERRORS:
            logger.warning(
                "Embedding scoring failed, falling back to keyword scoring", exc_info=True
            )
            return self._fallback.score(candidates, product_names, preferences)


class RatingBonusRanking:
    """Add a fixed bonus to the recipes the user liked."""

    def __init__(
        self,
        base: RankingStrategy,
        liked_ids: set[int],
        bonus: float = RATING_BONUS,
    ) -> None:
        self._base = base
        self._liked_ids = liked_ids
        self._bonus = bonus

    def score(
        self,
        candidates: Sequence[dict],
        product_names: Sequence[str],
        preferences: Sequence[str],
    ) -> list[float]:
        scores = self._base.score(candidates, product_names, preferences)
        return [
            score + (self._bonus if int(row["id"]) in self._liked_ids else 0.0)
            for row, score in zip(candidates, scores)
        ]


def strategy_for(settings: Settings, liked_ids: set[int] | None = None) -> RankingStrategy:
    """Build the ranking chain: algorithm by settings, then the rating bonus."""
    keyword = KeywordRanking()
    base: RankingStrategy = keyword
    if settings.embeddings_enabled and embeddings.is_available():
        base = FallbackRanking(SemanticRanking(settings), keyword)
    return RatingBonusRanking(base, set(liked_ids or ()))


def _keyword_score(row: dict, product_names: Sequence[str], preferences: Sequence[str]) -> float:
    """Share of fridge products mentioned in the recipe, plus a preference bonus."""
    ingredients = str(row.get("ingredients") or "").lower()
    matched = sum(1 for name in product_names if name.lower() in ingredients)
    score = matched / len(product_names)
    if has_any_term(ingredients, preferences):
        score += PREFERENCE_BONUS
    return score
