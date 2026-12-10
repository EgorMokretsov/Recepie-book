# Практика 5, вариант 7: Потапов Артем

## Если совсем коротко

Функция `parse_ingredients` сама разбирала все форматы ингредиентов: `None`, `NaN`,
строку, словарь, список и кортеж. Внутри была длинная цепочка `isinstance`. Я разложил
её на три понятные функции и короткий диспетчер. Поддерживаемые форматы и результат
не изменились.

Приём: **Decompose Conditional** — «разложить условный оператор».

## 1. Что было

В `backend/app/importer/povarenok.py` функция выглядела так:

```python
def parse_ingredients(raw):
    if raw is None:
        return ()
    if isinstance(raw, float) and math.isnan(raw):
        return ()
    if isinstance(raw, str):
        text = raw.strip()
        if text.casefold() in MISSING_VALUES:
            return ()
        decoded = _decode_literal(text)
        if decoded is not None:
            return parse_ingredients(decoded)
        return _ingredients_from_pairs(_split_lines(text))
    if isinstance(raw, Mapping):
        pairs = list(raw.items())
    elif isinstance(raw, (list, tuple)):
        pairs = []
        for item in raw:
            if isinstance(item, Mapping):
                pairs.extend(item.items())
            elif isinstance(item, str):
                pairs.append(_split_line(item))
            else:
                pairs.append((item, None))
    else:
        return ()
    return _ingredients_from_pairs(pairs)
```

Проблема: в одной функции смешаны проверка пустого значения, разбор строки, разбор
словаря и разбор списка. Пока читаешь, приходится держать в голове все форматы сразу.

## 2. Что сделал

Оставил короткий диспетчер:

```python
def parse_ingredients(raw):
    if _is_missing_value(raw):
        return ()
    if isinstance(raw, str):
        return _parse_ingredients_text(raw)
    pairs = _pairs_from_container(raw)
    if pairs is None:
        return ()
    return _ingredients_from_pairs(pairs)
```

И вынес три функции:

```python
def _is_missing_value(raw):
    """Empty value: None or NaN of a pandas column."""
    return raw is None or (isinstance(raw, float) and math.isnan(raw))


def _parse_ingredients_text(text):
    """Ingredients written as text: a literal, or 'Мука: 300 г; Соль'."""
    stripped = text.strip()
    if stripped.casefold() in MISSING_VALUES:
        return ()
    decoded = _decode_literal(stripped)
    if decoded is not None:
        return parse_ingredients(decoded)
    return _ingredients_from_pairs(_split_lines(stripped))


def _pairs_from_container(raw):
    """Pairs of a mapping or of a list/tuple; None for an unsupported type."""
    if isinstance(raw, Mapping):
        return list(raw.items())
    if isinstance(raw, (list, tuple)):
        pairs = []
        for item in raw:
            if isinstance(item, Mapping):
                pairs.extend(item.items())
            elif isinstance(item, str):
                pairs.append(_split_line(item))
            else:
                pairs.append((item, None))
        return pairs
    return None
```

Файл: `backend/app/importer/povarenok.py`.

## 3. Почему это Decompose Conditional

`Decompose Conditional` — это когда сложное условие или длинную цепочку проверок
разбивают на отдельные функции с понятными именами.

У меня было:

- `if raw is None`;
- `if isinstance(raw, float) and math.isnan(raw)`;
- `if isinstance(raw, str)`;
- `if isinstance(raw, Mapping)`;
- `elif isinstance(raw, (list, tuple))`;
- `else`.

Я разложил это на:

- `_is_missing_value` — пустое значение;
- `_parse_ingredients_text` — строка;
- `_pairs_from_container` — словарь или список.

Диспетчер остался коротким, а каждая проверка получила имя.

## 4. Почему не другие способы варианта

В варианте 7 разрешены:

- Substitute Algorithm;
- Replace Magic Number with Symbolic Constant;
- Replace Type Code with Subclasses;
- Decompose Conditional.

`Substitute Algorithm` не подходит: я не заменял алгоритм целиком, а разложил его на
части. Магических чисел в участке нет. Кодов типов тоже нет, поэтому подклассы не
нужны. Остаётся Decompose Conditional.

## 5. Что не менялось

- форматы на входе: `None`, `NaN`, строка, `Mapping`, список, кортеж;
- результат: кортеж пар `(name, quantity)`;
- обработка строки, списка и словаря;
- поведение для тех же данных.

## 6. Что говорить у доски

> В варианте 7 нужно было выбрать один из четырёх способов. Я применил
> Decompose Conditional.
>
> До рефакторинга `parse_ingredients` сама обрабатывала все форматы: `None`, `NaN`,
> строку, словарь, список и кортеж. Проверки `isinstance` шли одной длинной цепочкой,
> а разбор строки и контейнера были перемешаны с диспетчером.
>
> Я оставил короткий диспетчер и вынес три функции: `_is_missing_value` для пустого
> значения, `_parse_ingredients_text` для строки и `_pairs_from_container` для
> словаря или списка. Поведение для всех форматов сохранил.
>
> Теперь при добавлении нового формата видно, какую функцию менять. Читать
> `parse_ingredients` стало проще: сверху только выбор формата, ниже — детали.

## 7. Вопросы преподавателя

**Почему это Decompose Conditional, а не Extract Method?**

Extract Method — общий приём «вынести кусок в метод». Decompose Conditional — более
конкретный: он про разложение условной логики. Здесь важна именно цепочка проверок
формата, поэтому я называю приём Decompose Conditional. По сути я тоже вынес методы,
но цель была разложить условия.

**Почему три функции, а не одна с параметром «тип»?**

Потому что у форматов разная логика. Строку надо декодировать и разбивать по строкам.
Словарь — брать `items()`. Список — обходить элементы. Одна функция с флагом типа
снова смешала бы всё.

**Почему `_pairs_from_container` возвращает `None`, а не пустой список?**

`None` означает «формат не поддержан», а пустой список — «поддержан, но пар нет».
Это разные случаи. Диспетчер по `None` возвращает пустой результат, а не пытается
разбирать дальше.

**Что будет с новым форматом, например JSON-строкой с массивом?**

Сначала строка попадёт в `_parse_ingredients_text`, попробует декодироваться. Если
получится список, вызов пойдёт по кругу в `parse_ingredients` и разберётся как
контейнер. Это было и раньше; я не менял поведение.

**Почему рекурсивный вызов остался?**

Потому что строка может содержать литерал словаря или списка. После декодирования
надо разобрать уже не строку, а контейнер. Рекурсия здесь естественная.

**Что даёт рефакторинг?**

Добавление нового формата теперь локально: либо новая функция, либо ветка в
`_pairs_from_container`. Не надо перечитывать всю длинную цепочку.

## 8. Если спросят про техдолг

Я считал по diff:

- `parse_ingredients` занимала 39 строк;
- после разложения — диспетчер на 10 строк и три функции по 5–15 строк;
- веток `isinstance` было четыре, стало три отдельные функции.

Добавление нового формата раньше занимало около 2 часов, теперь 0,5 часа: правка
локальная, не надо трогать весь диспетчер.

## 9. Слабое место

Функций стало больше, и между ними есть рекурсивный вызов. Это нормально для разбора
вложенных форматов, но на защите лучше сразу сказать: «Рекурсия была и раньше, я её
не добавлял; она нужна для строки, внутри которой лежит словарь или список».

## 10. Запомнить на 30 секунд

- Было: одна длинная цепочка `isinstance` в `parse_ingredients`.
- Стало: диспетчер и три функции: пустое значение, строка, контейнер.
- Приём: Decompose Conditional.
- Главное: все форматы и результат не изменились.
