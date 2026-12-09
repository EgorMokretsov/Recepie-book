"""Contract tests of the vectorizer backends (practice 6, variant 5)."""

from __future__ import annotations

import pytest

from app.config import Settings
from app.ml import engine, knn, vectorizer
from app.ml.model import TfidfModel

TEXTS = ["молоко, мука", "молоко, сахар", "яйца"]
MILK_SOUP = {"id": 1, "recipe_name": "Milk soup", "ingredients": "milk, sugar, rice"}
PEANUT_COOKIES = {"id": 2, "recipe_name": "Peanut cookies", "ingredients": "peanuts, flour"}
TOMATO_SALAD = {"id": 3, "recipe_name": "Tomato salad", "ingredients": "tomato, cucumber"}
RECIPES = [MILK_SOUP, PEANUT_COOKIES, TOMATO_SALAD]


def _model() -> TfidfModel:
    return TfidfModel(
        idf={"молоко": 1.0, "мука": 2.0, "сахар": 1.5, "яйца": 2.5},
        default_idf=3.0,
        documents=100,
    )


def _assert_contract(encoder: vectorizer.TextEncoder) -> None:
    """Postconditions every encoder must satisfy for its vectors."""
    vectors = encoder.encode(TEXTS)
    assert len(vectors) == len(TEXTS)
    assert encoder.centroid([]) == {}
    profile = encoder.centroid(vectors)
    assert encoder.similarity(vectors[0], vectors[0]) == pytest.approx(1.0)
    left = encoder.similarity(vectors[0], vectors[1])
    right = encoder.similarity(vectors[1], vectors[0])
    assert left == pytest.approx(right)
    assert 0.0 <= left <= 1.0
    assert encoder.similarity(profile, profile) == pytest.approx(1.0)


def test_sparse_bow_encoder_contract() -> None:
    _assert_contract(vectorizer.SparseBowEncoder())


def test_tfidf_encoder_contract() -> None:
    _assert_contract(vectorizer.TfidfEncoder(_model()))


def test_sbert_encoder_contract(monkeypatch) -> None:
    monkeypatch.setattr(
        vectorizer.embeddings,
        "encode",
        lambda texts, model_name: [[1.0, 0.0] for _ in texts],
    )
    _assert_contract(vectorizer.SbertEncoder("all-MiniLM-L6-v2"))


def test_encoder_for_selects_sparse_without_a_model() -> None:
    encoder = vectorizer.encoder_for(Settings({}))
    assert isinstance(encoder, vectorizer.SparseBowEncoder)
    assert encoder.name == vectorizer.SPARSE_BACKEND


def test_encoder_for_selects_tfidf_when_a_model_is_loaded() -> None:
    encoder = vectorizer.encoder_for(Settings({}), _model())
    assert isinstance(encoder, vectorizer.TfidfEncoder)
    assert encoder.name == vectorizer.TFIDF_BACKEND


def test_encoder_for_prefers_sbert_when_available(monkeypatch) -> None:
    monkeypatch.setattr(vectorizer.embeddings, "is_available", lambda: True)
    monkeypatch.setattr(
        vectorizer.embeddings,
        "encode",
        lambda texts, model_name: [[1.0, 0.0] for _ in texts],
    )
    encoder = vectorizer.encoder_for(Settings({"EMBEDDINGS_ENABLED": "true"}), _model())
    assert isinstance(encoder, vectorizer.FallbackEncoder)
    encoder.encode(TEXTS)
    assert encoder.name == vectorizer.SBERT_BACKEND


def test_fallback_encoder_switches_to_the_next_backend(monkeypatch) -> None:
    def broken(texts, model_name):
        raise ValueError("model is not available")

    monkeypatch.setattr(vectorizer.embeddings, "encode", broken)
    encoder = vectorizer.FallbackEncoder(
        vectorizer.SbertEncoder("all-MiniLM-L6-v2"),
        vectorizer.SparseBowEncoder(),
    )
    vectors = encoder.encode(TEXTS)
    assert encoder.name == vectorizer.SPARSE_BACKEND
    assert len(vectors) == len(TEXTS)
    assert encoder.similarity(vectors[0], vectors[0]) == pytest.approx(1.0)


def test_engine_accepts_an_injected_encoder() -> None:
    """The pipeline depends on the TextEncoder interface, not on a concrete backend."""

    class FixedEncoder(vectorizer.TextEncoder):
        name = "fixed-test-encoder"

        def encode(self, texts):
            return [{"milk": 1.0} for _ in texts]

    outcome = engine.recommend_safe_recipes(
        favourites=[MILK_SOUP],
        fridge_products=[],
        allergies=[],
        recipes=RECIPES,
        limit=2,
        neighbours=10,
        settings=Settings({}),
        encoder=FixedEncoder(),
    )
    assert outcome["stats"]["vectorizer"] == "fixed-test-encoder"
    assert len(outcome["recipes"]) == 2


def test_mixed_backends_are_rejected() -> None:
    sparse = vectorizer.sparse_vector("молоко")
    dense = [1.0, 0.0]
    with pytest.raises(ValueError, match="must not be mixed"):
        vectorizer.similarity(sparse, dense)


def test_knn_accepts_a_custom_metric() -> None:
    """KNN stays usable with the metric of the selected encoder."""
    candidates = [{"a": 1.0}, {"b": 1.0}]
    order = knn.k_nearest({"a": 1.0}, candidates, k=2, metric=lambda left, right: 1.0)
    assert [index for index, _ in order] == [0, 1]
