# Вариант 7. Фасад профиля предпочтений

**Участник:** Потапов Артем. **Ветка:** `refactor/pract6-facade`.
**Файлы:** `backend/app/services/profile_facade.py`,
`backend/app/services/rating_service.py`, `backend/app/api/ratings.py`,
`backend/tests/test_profile_facade.py`.

## 1. Что было

Ответ `GET /profile/preferences` собирался в `rating_service.preferences`, а endpoint
вызывал сервис напрямую. Сервис оценок одновременно отвечал за:

1. поиск пользователя и проверку, что он существует;
2. список оценок с названиями рецептов;
3. подсчёт лайков и дизлайков;
4. аллергии из нормализованной таблицы и откат к текстовой колонке `users`;
5. сериализацию `created_at`.

```python
def preferences(db, user_id):
    user = users_model.get_user_by_id(db, user_id)
    if user is None:
        raise Unauthorized(...)
    rows = ratings_model.list_rated_recipes(db, user_id)
    totals = ratings_model.counts(db, user_id)
    allergies = users_model.list_user_allergies(db, user_id) or parse_terms(user["allergies"])
    return {...}
```

Проблемы:

1. Сервис оценок зависел от `users_model` и правила отката аллергий, хотя его основная
   задача – поставить или снять оценку.
2. HTTP-слой знал, из каких трёх источников собирается профиль.
3. Правило «нормализованная таблица важнее текстовой колонки» дублировалось в
   рекомендациях и в профиле, и его легко было разойтись.
4. Добавление нового поля профиля (например, счётчика избранного) требовало правки
   сервиса оценок и endpoint.

## 2. Что сделано

Новый `app/services/profile_facade.py`:

- `ProfileFacade(db)` – фасад над подсистемой профиля;
- `preferences(user_id)` – единственный метод, который возвращает готовый ответ API;
- `profile_facade.preferences(db, user_id)` – короткая функция для HTTP-слоя.

Внутри фасада остались `users_model`, `ratings_model`, `serializers` и правило отката
аллергий. `rating_service` больше не знает про профиль: из него удалены метод
`preferences` и импорты `users_model`, `Unauthorized`, `parse_terms`.

```python
# app/api/ratings.py
@bp.get("/profile/preferences")
@token_required
def preferences() -> tuple:
    return jsonify(profile_facade.preferences(get_db(), current_user_id())), 200
```

Форма ответа не изменилась: `liked`, `disliked`, `allergies`, `ratings` с теми же
полями.

## 3. Почему это фасад

Фасад даёт один простой интерфейс к трём модулям и скрывает порядок их вызова. Клиент
(endpoint) не знает, что аллергии лежат в двух местах, а оценки нужно соединить с
названиями рецептов. Подсистему можно менять внутри фасада, не трогая HTTP-слой.

## 4. Тесты

`tests/test_profile_facade.py`:

- фасад собирает оценки, суммы и аллергии в том же виде, что и endpoint;
- при отсутствии нормализованных аллергий работает откат к текстовой колонке;
- нормализованные аллергии важнее текстовой колонки;
- несуществующий пользователь даёт `Unauthorized`.

Существующий `tests/test_ratings.py` проверяет endpoint и не изменялся.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Модулей, которые знает endpoint профиля | 1 сервис | 1 фасад |
| Причин изменения `rating_service` | 2 (оценки и профиль) | 1 (оценки) |
| Мест с правилом отката аллергий | 2 | 1 (фасад) |
| Тестов на профиль | интеграционные | 4 + интеграционные |

Технический долг участка: новое поле профиля требовало правки сервиса оценок и
endpoint, 40–60 минут; после фасада – 15–20 минут в одном модуле.
