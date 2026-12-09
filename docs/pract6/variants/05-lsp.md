# Вариант 5. Подстановка бэкендов векторизации (LSP)

**Участник:** Савчук Иван. **Ветка:** `refactor/pract6-lsp`.
**Файлы:** `backend/app/ml/vectorizer.py`, `backend/app/ml/engine.py`,
`backend/app/ml/knn.py`, `backend/tests/test_ml_encoder.py`.

## 1. Что было

`encode_texts` возвращала пару «векторы + имя бэкенда», а сами векторы были либо
словарём, либо списком:

```python
def encode_texts(texts, settings, model=None) -> tuple[list[Vector], str]:
    if settings.embeddings_enabled and embeddings.is_available():
        try:
            dense = embeddings.encode(list(texts), settings.embedding_model)
        except EMBEDDING_ERRORS:
            logger.warning("SBERT vectorization failed, ...")
        else:
            return [list(vector) for vector in dense], SBERT_BACKEND
    if model is not None:
        return [model.vector(text) for text in texts], TFIDF_BACKEND
    return [sparse_vector(text) for text in texts], SPARSE_BACKEND
```

Дальше `centroid` и `similarity` проверяли `isinstance`, `engine.py` получал строку
`backend` и по ней строил статистику, а `knn.py` вызывал глобальную `similarity`.
Смешивание бэкендов обнаруживалось только внутри пайплайна исключением
`ValueError("Vector backends must not be mixed")`.

Проблемы:

1. Клиент (engine) знал, что бэкендов несколько, и получал их имя как отдельное значение.
2. Контракт бэкенда нигде не был описан: одна и та же функция возвращала разные типы.
3. Добавление бэкенда требовало правки `encode_texts`, `centroid`, `similarity` и,
   возможно, engine.
4. Проверить подстановку одного бэкенда вместо другого можно было только через весь
   пайплайн.

## 2. Что сделано

В `vectorizer.py` появился интерфейс `TextEncoder` и реализации:

| Класс | Бэкенд | Что делает |
|---|---|---|
| `SparseBowEncoder` | `sparse-bow` | bag-of-lemmas, вес каждого леммы 1.0 |
| `TfidfEncoder` | `tf-idf-v1` | веса IDF из артефакта `v1.json` |
| `SbertEncoder` | `sbert` | плотные эмбеддинги SBERT |
| `FallbackEncoder` | по факту | SBERT с откатом на TF-IDF или bag-of-lemmas |
| `encoder_for` | – | выбирает бэкенд по настройкам и наличию модели |

Контракт описан в базовом классе: `encode` возвращает ровно один вектор на текст,
`centroid([]) == {}`, `similarity` симметрична и лежит в `[0, 1]`. `FallbackEncoder`
сообщает в `name` тот бэкенд, который реально отработал, поэтому статистика ответа
остаётся прежней.

`engine.recommend_safe_recipes` принимает необязательный `encoder`; если он не передан,
вызывается `encoder_for`. Внутри нет ни одной проверки типа вектора:

```python
vector_encoder = encoder or vectorizer.encoder_for(settings, model)
vectors = vector_encoder.encode(texts)
profile = vector_encoder.centroid(vectors[: len(sample_texts)])
nearest = knn.k_nearest(
    profile, recipe_vectors, k=neighbours, metric=vector_encoder.similarity
)
backend = vector_encoder.name
```

`knn.k_nearest` получил параметр `metric` со значением по умолчанию, поэтому старые
вызовы не изменились.

## 3. Почему это LSP

Все реализации подставляются вместо базового `TextEncoder` без изменения клиента:
engine и knn работают с `encode`, `centroid`, `similarity` и `name`. Контрактный тест
прогоняет один и тот же набор текстов через каждый бэкенд и проверяет одни и те же
постусловия, поэтому нарушение подстановки ловится тестом, а не в продакшене.

## 4. Тесты

`tests/test_ml_encoder.py`:

- контракт для `SparseBowEncoder`, `TfidfEncoder`, `SbertEncoder`;
- `encoder_for` выбирает sparse без модели, TF-IDF с моделью и SBERT при доступном стеке;
- `FallbackEncoder` переключается на следующий бэкенд и меняет `name`;
- engine принимает произвольный `TextEncoder` и сообщает его имя в статистике;
- смешивание разреженного и плотного векторов по-прежнему даёт понятную ошибку;
- KNN работает с переданной метрикой.

Старые тесты `tests/test_ml_engine.py` не изменялись: порядок рекомендаций и статистика
те же.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Проверок `isinstance` при векторизации | 2 | 0 в engine и knn |
| Явных классов бэкендов | 0 | 4 + интерфейс |
| Контрактных тестов | 0 | 8 |
| Точек правки при новом бэкенде | `encode_texts`, `centroid`, `similarity` | новый класс + `encoder_for` |

Технический долг участка: добавление бэкенда занимало 2–3 часа и требовало правки трёх
функций; после выноса – 40–60 минут, потому что новый класс проверяется тем же
контрактным тестом.
