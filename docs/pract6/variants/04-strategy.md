# Вариант 4. Стратегия ранжирования

**Участник:** Тропина Елизавета. **Ветка:** `refactor/pract6-strategy`.
**Файлы:** `backend/app/services/ranking.py`,
`backend/app/services/recommendation_service.py`,
`backend/tests/test_recommendation_ranking.py`.

## 1. Что было

В `recommendation_service.py` выбор алгоритма был зашит в три ветвления:

```python
def _score_candidates(candidates, product_names, preferences, settings):
    if settings.embeddings_enabled and embeddings.is_available():
        try:
            return _semantic_scores(candidates, product_names, preferences, settings)
        except EMBEDDING_ERRORS:
            logger.warning("Embedding scoring failed, falling back to keyword scoring", ...)
    return [_keyword_score(row, product_names, preferences) for row in candidates]
```

Дополнительно сервис сам прибавлял бонус за лайк:

```python
scores = [
    score + (RATING_BONUS if int(row["id"]) in liked_ids else 0.0)
    for row, score in zip(candidates, scores)
]
```

Проблемы:

1. Новый алгоритм ранжирования требует правки `_score_candidates`, то есть нарушает OCP.
2. Проверка `embeddings.is_available()`, `try/except` и откат на keyword перемешаны с
   бизнес-логикой рекомендаций.
3. Бонус за лайк – отдельный проход по списку в сервисе, хотя это часть ранжирования.
4. Алгоритмы нельзя проверить по отдельности без базы и Flask.

## 2. Что сделано

Новый модуль `ranking.py` содержит:

- `RankingStrategy` – протокол с одним методом `score(candidates, products, preferences)`;
- `KeywordRanking` – доля продуктов холодильника в тексте рецепта плюс бонус за
  предпочтение;
- `SemanticRanking` – косинусная близость SBERT-эмбеддингов;
- `FallbackRanking` – семантическое ранжирование с откатом на keyword при ошибке модели;
- `RatingBonusRanking` – декоратор, прибавляющий бонус за лайк;
- `strategy_for(settings, liked_ids)` – собирает цепочку в прежнем порядке.

Сервис теперь делает один вызов:

```python
strategy = ranking.strategy_for(settings, liked_ids)
scores = strategy.score(candidates, product_names, preferences)
```

Порядок и результаты сохранены: при выключенных эмбеддингах работает keyword, при
включённых и доступных – SBERT с откатом на keyword, лайк даёт `+0.3`, дизлайк
отфильтровывается до ранжирования.

## 3. Почему это стратегия

`recommendation_service` зависит только от протокола `RankingStrategy` и не знает, какой
алгоритм выбран. Замена алгоритма – новый класс с методом `score`, а не правка сервиса.
`FallbackRanking` и `RatingBonusRanking` – композиция стратегий: они тоже реализуют
протокол и могут оборачивать друг друга.

## 4. Тесты

`tests/test_recommendation_ranking.py`:

- keyword-ранжирование считает долю продуктов и добавляет бонус за предпочтение;
- пустой холодильник даёт нулевые scores;
- бонус за лайк получает только лайкнутый рецепт;
- `FallbackRanking` возвращает keyword-оценки при исключении модели;
- `strategy_for` выбирает keyword при выключенных эмбеддингах и семантику при доступной
  модели;
- при падении `encode` цепочка откатывается на keyword;
- число оценок всегда равно числу кандидатов.

Интеграционные тесты рекомендаций и smart-режима не изменялись и остались зелёными.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Ветвлений выбора алгоритма в сервисе | 3 | 0 |
| Классов алгоритмов | нет | 4 + протокол |
| Тестов на ранжирование | 0 | 10 |
| Точек правки при новом алгоритме | `_score_candidates` | новый класс + `strategy_for` |

Технический долг участка: добавление нового алгоритма занимало 1–2 часа и требовало
разобраться в сервисе; после выноса – 30–40 минут, потому что новый класс тестируется
отдельно и не трогает рекомендации.
