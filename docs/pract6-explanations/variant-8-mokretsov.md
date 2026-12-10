# Практика 6, вариант 8: Мокрецов Егор

## Если совсем коротко

В практике 6 нужно было показать архитектуру, разобрать SOLID и модернизировать
один участок своим паттерном.

Мой вариант — **цепочка обязанностей в валидации**. Раньше `_validated` был длинным
методом с набором однотипных проверок. Я разложил проверки на классы-правила и
связал их в цепочку.

## 1. Что за приложение

Recepie Book — сервис для готовки из домашних продуктов. Пользователь может создавать
свои рецепты. Перед сохранением рецепт нужно проверить: название, ингредиенты,
инструкции, сложность, время.

Валидация — это набор правил. Если добавить новое поле, хочется добавить одно правило,
а не переписывать весь метод.

## 2. Архитектура простыми словами

```text
React-клиент
    |
Flask API
    |
Сервисы: рецепты, пользователи, рекомендации
    |
Валидация -> модели -> Database
    |
PostgreSQL
```

Валидация стоит между API и моделью. Она не должна зависеть от Flask: это чистая
проверка данных.

## 3. SOLID на пальцах

- **S:** одна причина изменения.
- **O:** новое поведение — новый код.
- **L:** реализации можно менять местами.
- **I:** интерфейс маленький.
- **D:** зависимость от абстракции.

Мой вариант — про **S** и **O**.

## 4. Мой паттерн: цепочка обязанностей

### Что было

В `recipe_service.py` был метод `_validated`, который проверял всё сразу:

```python
def _validated(payload):
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ApiError(...)
    ingredients = payload.get("ingredients")
    if not isinstance(ingredients, str) or not ingredients.strip():
        raise ApiError(...)
    instructions = payload.get("instructions")
    if not isinstance(instructions, str) or not instructions.strip():
        raise ApiError(...)
    difficulty = payload.get("difficulty_level")
    if not isinstance(difficulty, str) or not difficulty.strip():
        raise ApiError(...)
    time = payload.get("cooking_time_minutes")
    if time is not None and (not isinstance(time, int) or time < 1):
        raise ApiError(...)
    return {...}
```

Проблемы:

- пять однотипных проверок в одном месте;
- порядок проверок неявный;
- новое поле — правка середины метода;
- метод трудно читать и менять.

### Что стало

Появился общий обработчик:

```python
class ValidationHandler(ABC):
    def __init__(self, next_handler=None):
        self._next = next_handler

    def set_next(self, handler):
        self._next = handler
        return handler

    def handle(self, payload, result):
        self.validate(payload, result)
        if self._next is not None:
            return self._next.handle(payload, result)
        return result

    @abstractmethod
    def validate(self, payload, result):
        ...
```

И конкретные правила:

```python
class RequiredTextHandler(ValidationHandler):
    def __init__(self, field, max_length):
        super().__init__()
        self._field = field
        self._max_length = max_length

    def validate(self, payload, result):
        result[self._field] = require_string(
            payload, self._field, max_length=self._max_length
        )


class OptionalIntRangeHandler(ValidationHandler):
    def __init__(self, field, minimum, maximum):
        super().__init__()
        self._field = field
        self._minimum = minimum
        self._maximum = maximum

    def validate(self, payload, result):
        result[self._field] = optional_int_in_range(
            payload, self._field, minimum=self._minimum, maximum=self._maximum
        )
```

Отдельный объект `ValidationChain` связывает обработчики и запускает первый:

```python
class ValidationChain:
    def __init__(self, handlers):
        self._handlers = list(handlers)
        for current, next_handler in zip(self._handlers, self._handlers[1:]):
            current.set_next(next_handler)
        self._head = self._handlers[0]

    def validate(self, payload):
        return self._head.handle(payload, {})
```

Цепочка собирается в `build_recipe_input_chain`, а `validate_recipe_payload`
вызывает её:

```python
RECIPE_INPUT_CHAIN = build_recipe_input_chain()

def validate_recipe_payload(payload):
    return RECIPE_INPUT_CHAIN.validate(payload)
```

Файлы: `backend/app/services/recipe_validation.py`,
`services/recipe_service.py`.

## 5. Почему это цепочка обязанностей

**Цепочка обязанностей** — это когда запрос проходит через несколько обработчиков,
и каждый делает свою часть работы.

У меня:

- запрос — это `payload` рецепта;
- обработчики — правила валидации;
- каждое правило проверяет своё поле и передаёт данные дальше;
- ошибка прерывает цепочку.

Клиент не знает, сколько правил внутри. Он вызывает `validate_recipe_payload`.

## 6. Почему это SOLID

**SRP:** одно правило — один класс. `RequiredTextHandler` проверяет обязательный
текст, `OptionalIntRangeHandler` — необязательное число в диапазоне.

**OCP:** новое поле — новый обработчик и одно звено в цепочке. Старые правила не
меняются.

**ISP:** у обработчика один метод `validate`. Никаких лишних методов.

## 7. Что говорить у доски

> В практике 6 я разбирал архитектуру и SOLID, а мой вариант — цепочка обязанностей
> в валидации.
>
> До модернизации `_validated` проверял все поля одним длинным методом: пять
> однотипных проверок подряд. Новое поле требовало правки середины метода, а порядок
> проверок был неявным.
>
> Я вынес правила в классы `RequiredTextHandler` и `OptionalIntRangeHandler` с общим
> методом `validate`. Правила собираются в цепочку в `validate_recipe_payload`.
>
> Это усиливает SRP и OCP: одно правило — один класс, новое поле — новый обработчик.
> Порядок проверок и тексты ошибок сохранились.

## 8. Вопросы преподавателя

**Почему это цепочка обязанностей, а не просто список функций?**

Потому что обработчики связаны: каждый получает данные, проверяет своё поле и
передаёт дальше. Ошибка прерывает цепочку. Это структура «звено за звеном», а не
набор независимых функций.

**Почему не простой цикл по списку правил?**

Цикл тоже возможен, но тогда правила должны быть одинаковыми функциями с общей
сигнатурой. Классы позволяют хранить параметры правила: имя поля, максимальную
длину, диапазон. Цепочка делает порядок явным.

**Почему `RequiredTextHandler` один класс на четыре поля?**

Потому что логика одинаковая: обязательный текст с максимальной длиной. Отличаются
только имя поля и лимит. Создавать четыре почти одинаковых класса было бы
дублированием.

**Почему `OptionalIntRangeHandler` отдельный?**

Потому что у него другая логика: значение необязательное, должно быть целым и
попадать в диапазон. Это другое правило, ему нужен свой класс.

**Что будет, если добавить новое поле?**

Добавляю обработчик и одно звено в цепочку. Старые обработчики не меняются.

**Почему валидация не в API?**

Потому что это бизнес-правило, а не HTTP. API должно принимать запрос и возвращать
ответ, а проверка полей — задача сервиса. Так валидацию можно использовать и в
других местах.

## 9. Что не менялось

- обязательные поля;
- максимальные длины;
- диапазон времени;
- тексты ошибок;
- ответы `POST` и `PUT /recipes`.

## 10. Если спросят про техдолг

Я считал по числу однотипных вызовов:

- в `_validated` было 4 однотипных вызова, стало 0;
- правил-классов появилось 2;
- новое поле раньше добавлялось правкой четырёх мест и занимало около 1,5 часа;
- теперь 0,3 часа: обработчик и звено цепочки.

## 11. Слабое место

Цепочка задаётся вручную в `validate_recipe_payload`. Если правил станет очень много,
это место начнёт расти. Но сейчас правил пять, и цепочка читается как список
проверок. Если понадобится, её можно собирать из конфигурации, но это уже отдельная
задача.

## 12. Запомнить на 30 секунд

- Было: `_validated` с пятью проверками в одном методе.
- Стало: обработчики-правила и цепочка `validate_recipe_payload`.
- Принцип: SRP и OCP.
- Главное: новое поле — новый обработчик, старые правила не меняются.
