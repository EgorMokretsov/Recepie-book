# Практика 5, вариант 4: Тропина Елизавета

## Если совсем коротко

Результаты рекомендаций раньше были словарями с ключами `recipe`, `similarity`,
`score`, `matched_products`. Ключи никто не проверял: опечатка в `score` не видна до
запуска. Я заменил словари на маленький класс `ScoredRecipe` с четырьмя полями.
Поведение рекомендаций не изменилось.

Приём: **Replace Array with Object** по смыслу. Формально у меня был словарь, а не
массив, поэтому это замена составной структуры объектом.

## 1. Что было

В `backend/app/ml/engine.py` каждый кандидат складывался в словарь:

```python
scored: list[dict] = []
for index, similarity in nearest:
    row = safe[index]
    matched_products = _matching_products(row, fridge_products)
    share = len(matched_products) / len(fridge_products) if fridge_products else 0.0
    scored.append(
        {
            "recipe": row,
            "similarity": similarity,
            "score": similarity + FRIDGE_BONUS * share,
            "matched_products": matched_products,
        }
    )

ranked = sorted(scored, key=lambda entry: entry["score"], reverse=True)
selected = [entry for entry in ranked if entry["score"] > 0][: max(limit, 0)]
```

Что здесь не так:

- ключи — просто строки, редактор не подскажет опечатку;
- если написать `entry["scor"]`, ошибка появится только во время выполнения;
- непонятно, какие поля обязательны, а какие можно не заполнять;
- сортировка и фильтр обращаются к словарю по строкам.

## 2. Что сделал

Добавил `ScoredRecipe` — маленький класс с явными полями:

```python
@dataclass(frozen=True)
class ScoredRecipe:
    recipe: Mapping[str, Any]
    similarity: float
    score: float
    matched_products: tuple[str, ...]
```

Теперь создание, сортировка и фильтр работают с полями:

```python
scored: list[ScoredRecipe] = []
for index, similarity in nearest:
    row = safe[index]
    matched_products = _matching_products(row, fridge_products)
    share = len(matched_products) / len(fridge_products) if fridge_products else 0.0
    scored.append(
        ScoredRecipe(
            recipe=row,
            similarity=similarity,
            score=similarity + FRIDGE_BONUS * share,
            matched_products=tuple(matched_products),
        )
    )

ranked = sorted(scored, key=lambda entry: entry.score, reverse=True)
selected = [entry for entry in ranked if entry.score > 0][: max(limit, 0)]
```

В сервисе одно обращение тоже стало полем:

```python
# было
selected = [entry["recipe"] for entry in outcome["recipes"]]

# стало
selected = [entry.recipe for entry in outcome["recipes"]]
```

Файлы: `backend/app/ml/engine.py` и
`backend/app/services/smart_recommendation_service.py`.

## 3. Почему это Replace Array with Object

Способ означает: заменить «составную» структуру данных объектом с понятными полями.
Обычно заменяют массив, где по индексам лежат разные значения. У меня был словарь,
где по ключам лежали разные значения. Смысл тот же: вместо набора безымянных ячеек
появляется объект, у которого есть имя и поля.

`ScoredRecipe` — это не просто «класс ради класса». Он:

- задаёт точный состав результата;
- не даёт перепутать имя поля;
- делает код сортировки и фильтрации читаемым.

## 4. Почему не другие способы варианта

В варианте 4 разрешены:

- Replace Temp with Query;
- Replace Array with Object;
- Replace Type Code with State/Strategy;
- Replace Error Code with Exception.

Replace Temp with Query мог бы убрать временную переменную, но главная проблема была
не в ней, а в непроверяемых ключах. Replace Type Code with State/Strategy не подходит:
в участке нет кода типа. Replace Error Code with Exception тоже не подходит: здесь
нет кодов ошибок.

## 5. Что не менялось

- `outcome` остаётся словарём с ключами `"recipes"` и `"stats"`;
- названия полей ответа API прежние;
- порядок рекомендаций прежний;
- `knn.py` и `vectorizer.py` не тронуты.

## 6. Что говорить у доски

> В варианте 4 нужно было выбрать один из четырёх способов. Я применил
> Replace Array with Object по смыслу: заменил словари результатов объектом
> `ScoredRecipe` с четырьмя полями.
>
> До рефакторинга каждый кандидат был словарём с ключами `recipe`, `similarity`,
> `score`, `matched_products`. Ключи нигде не проверялись. Если опечататься в `score`,
> ошибка вылезет только при запуске. Сортировка и фильтр обращались к словарю по
> строкам.
>
> Теперь есть frozen dataclass `ScoredRecipe`. Создание идёт через конструктор,
> сортировка читает `entry.score`, фильтр тоже. В сервисе `entry["recipe"]` заменён
> на `entry.recipe`.
>
> Поведение не изменилось: те же кандидаты, тот же порядок, тот же ответ API. Но
> состав результата теперь виден в типе, а не в договорённости между разработчиками.

## 7. Вопросы преподавателя

**Почему ты называешь это Replace Array with Object, если у тебя был словарь?**

Строго говоря, исходная структура — словарь. Replace Array with Object — ближайший
разрешённый способ по смыслу: заменить составную структуру с безымянными ячейками
объектом с явными полями. Если преподаватель хочет буквальный массив, лучше сразу
признать: «Да, формально это замена словаря объектом, но задача та же — убрать
непроверяемые ключи». Не надо спорить с терминологией.

**Почему dataclass, а не обычный класс?**

Dataclass сам создаёт конструктор, `__repr__` и сравнение. Мне не нужно писать
шаблонный код руками. `frozen=True` запрещает менять поля после создания, чтобы
результат не поменялся случайно.

**Почему `matched_products` стал tuple, а не list?**

Tuple лучше подходит для неизменяемого результата: после создания его нельзя
случайно дополнить. Список можно было бы изменить, и результат стал бы другим.

**Почему не TypedDict?**

TypedDict проверяет только статически и только если код проверяет типы. Он не создаёт
объект и не даёт конструктора. Dataclass даёт и тип, и реальный объект.

**Что даёт такой рефакторинг?**

Опечатка в имени поля теперь ловится редактором и проверкой типов. Видно, из чего
состоит результат. Код сортировки читается как обычный текст, а не как работа со
словарём.

**Почему не заменил `outcome` тоже?**

`outcome` — это внешний контракт функции: `"recipes"` и `"stats"`. Его замена
потребовала бы менять сервис и, возможно, API. В варианте речь шла о результатах
рекомендаций, поэтому я ограничился `ScoredRecipe`. Это и есть граница изменения.

## 8. Если спросят про техдолг

Я считал по составу результата:

- было четыре ключа словаря;
- было три места обращения по строке;
- стало четыре поля класса.

Время оценил по двум похожим правкам выдачи: 2 часа до и 0,5 часа после. Основное
время уходило на поиск опечаток в ключах и проверку, что все места обновлены.

## 9. Слабое место

Формально это `Replace Data Value with Object`, а не буквальный `Replace Array with
Object`. Лучше не скрывать это, а объяснить: массив и словарь здесь решают одну
проблему — набор полей без имён. Если преподаватель принципиален, признай уточнение
и перейди к сути: ключи заменены полями.

## 10. Запомнить на 30 секунд

- Было: список словарей с ключами по договорённости.
- Стало: `ScoredRecipe` с полями `recipe`, `similarity`, `score`, `matched_products`.
- Приём: Replace Array with Object по смыслу.
- Главное: порядок рекомендаций и ответ API не изменились.
