# Вариант 8. Цепочка обязанностей в валидации рецепта

**Участник:** Мокрецов Егор. **Ветка:** `refactor/pract6-chain`.
**Файлы:** `backend/app/services/recipe_validation.py`,
`backend/app/services/recipe_service.py`, `backend/tests/test_recipe_validation.py`.

## 1. Что было

`recipe_service._validated` проверял пять полей одним словарным литералом:

```python
def _validated(payload: dict) -> dict:
    return {
        "name": require_string(payload, "name", max_length=MAX_RECIPE_NAME_LENGTH),
        "ingredients": require_string(payload, "ingredients", max_length=MAX_TEXT_FIELD_LENGTH),
        "instructions": require_string(payload, "instructions", max_length=MAX_INSTRUCTION_LENGTH),
        "difficulty_level": require_string(
            payload, "difficulty_level", max_length=MAX_DIFFICULTY_LENGTH
        ),
        "cooking_time_minutes": optional_int_in_range(
            payload, "cooking_time_minutes",
            minimum=MIN_COOKING_TIME_MINUTES, maximum=MAX_COOKING_TIME_MINUTES,
        ),
    }
```

Проблемы:

1. Порядок проверок важен (первая ошибка определяет ответ), но он неявно спрятан в
   порядке ключей словаря.
2. Новая проверка (например, запрет слишком длинного списка ингредиентов) требует
   правки литерала в середине функции.
3. Пять однотипных вызовов `require_string` отличаются только именем поля и лимитом.
4. Правило нельзя переиспользовать для близкой схемы, например для пользовательских
   рецептов.

## 2. Что сделано

Новый `app/services/recipe_validation.py`:

- `ValidationHandler` – звено цепочки: `validate` проверяет своё поле, `handle` вызывает
  следующее звено, `set_next` связывает звенья;
- `RequiredTextHandler` – обязательное строковое поле с максимальной длиной;
- `OptionalIntRangeHandler` – необязательное целое в диапазоне;
- `ValidationChain` – связывает обработчики и запускает первый;
- `build_recipe_input_chain` – собирает цепочку схемы `RecipeInput` в прежнем порядке;
- `validate_recipe_payload` – точка входа для сервиса.

```python
def build_recipe_input_chain() -> ValidationChain:
    return ValidationChain([
        RequiredTextHandler("name", MAX_RECIPE_NAME_LENGTH),
        RequiredTextHandler("ingredients", MAX_TEXT_FIELD_LENGTH),
        RequiredTextHandler("instructions", MAX_INSTRUCTION_LENGTH),
        RequiredTextHandler("difficulty_level", MAX_DIFFICULTY_LENGTH),
        OptionalIntRangeHandler("cooking_time_minutes", MIN, MAX),
    ])
```

`recipe_service` больше не содержит `_validated`: `create_recipe` и `update_recipe`
вызывают `validate_recipe_payload(payload)`.

## 3. Почему это цепочка обязанностей

Каждое звено отвечает за одно поле и не знает, сколько звеньев до и после него.
Обработчик может либо передать запрос дальше, либо остановить цепочку исключением
`BadRequest`, поэтому прежние коды и тексты ошибок сохраняются. Новая проверка – это
новый класс и один элемент списка в `build_recipe_input_chain`, существующие звенья не
меняются.

## 4. Тесты

`tests/test_recipe_validation.py`:

- корректный payload нормализуется, пробелы обрезаются;
- отсутствие `cooking_time_minutes` даёт `None`;
- каждое обязательное поле сообщает о себе;
- при пустом payload первым срабатывает `name`, как и раньше;
- проверяются максимальная длина названия и диапазон времени;
- строка вместо числа во времени даёт ошибку типа;
- цепочку можно расширить новым обработчиком без правки существующих;
- пустая цепочка возвращает пустой результат.

`tests/test_recipes.py` и `tests/test_user_recipes.py` не изменялись и остались
зелёными.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Однотипных вызовов в одной функции | 4 | 0 |
| Классов-правил | 0 | 2 + базовый |
| Мест правки при новом правиле | литерал `_validated` | новый класс + элемент цепочки |
| Тестов на валидацию рецепта | интеграционные | 12 + интеграционные |

Технический долг участка: добавление правила занимало 20–30 минут и требовало
перечитать весь литерал; после выноса – 10–15 минут, потому что правило изолировано и
проверяется отдельно.
