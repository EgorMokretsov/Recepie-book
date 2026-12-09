# Практика 6. Архитектура Recepie-book

Документ описывает архитектуру учебного проекта Recepie-book в том виде, в котором она
существует после спринтов 1–5. Схема и разбор используются в отчётах по практике 6:
части 1 и 2 общие для всех участников, часть 3 у каждого своя.

## 1. Назначение и границы системы

Recepie-book – веб-приложение для подбора рецептов по продуктам, которые уже есть у
пользователя. Пользователь ведёт «холодильник», ищет рецепты, добавляет их в избранное,
ставит оценки, запускает таймеры и собирает корзину недостающих ингредиентов во
ВкусВилле.

Границы:

- один веб-клиент (React SPA) и один HTTP-сервер (Flask);
- PostgreSQL как единственное хранилище данных;
- внешняя интеграция одна – MCP-сервер ВкусВилла, выключен по умолчанию;
- ML-подсистема и импортёр работают как отдельные процессы/режимы, но используют те же
  модели данных;
- мобильного клиента, админ-панели и фоновых очередей нет.

## 2. Схема компонентов

![Рисунок 1 – Компоненты Recepie-book и направления зависимостей](diagrams/architecture.png)

Схема читается сверху вниз: клиент вызывает HTTP-слой, тот – сервисы, сервисы – модели
данных. Слева внизу находится доступ к PostgreSQL, правее – необязательные подсистемы:
ML, интеграция с ВкусВиллом и импортёр. Пунктирные стрелки показывают необязательные
или внешние связи.

## 3. Компоненты

| Компонент | Ответственность | Ключевые файлы |
|---|---|---|
| Клиент React SPA | экраны, маршрутизация, хранение токена, вызовы API | `frontend/src/App.tsx`, `frontend/src/app/routes.ts`, `frontend/src/api/`, `frontend/src/auth/` |
| HTTP-слой | приём запросов, JWT, лимит запросов, CORS, ошибки, регистрация blueprints | `backend/app/__init__.py`, `backend/app/api/`, `backend/app/security.py`, `backend/app/errors.py` |
| Сервисы рецептов | каталог, поиск, карточка, пользовательские рецепты, валидация | `backend/app/services/recipe_service.py`, `user_recipe_service.py`, `recipe_presenter.py` |
| Сервисы пользователя | холодильник, избранное, оценки, таймеры, уведомления, профиль | `backend/app/services/fridge_service.py`, `favorites_service.py`, `rating_service.py`, `timer_service.py`, `notification_service.py`, `user_service.py` |
| Рекомендации | подбор по холодильнику, аллергенам и предпочтениям; baseline и ML-режим | `backend/app/services/recommendation_service.py`, `smart_recommendation_service.py`, `allergen_service.py`, `missing_ingredients.py` |
| Корзина | недостающие ингредиенты, количество упаковок, ссылка на корзину ВкусВилла | `backend/app/services/cart_service.py` |
| Доступ к данным | параметризованный SQL, транзакции, пул соединений | `backend/app/models/*.py`, `backend/app/db.py` |
| ML-подсистема | предобработка, векторизация, TF-IDF, KNN, аллергены, оценка качества | `backend/app/ml/*.py`, `backend/app/ml/artifacts/v1.json` |
| Импортёр | загрузка датасета, парсинг CSV и страниц, обогащение, нормализация количеств | `backend/app/importer/*.py` |
| Интеграция | JSON-RPC клиент MCP ВкусВилла, кэш поиска | `backend/app/integrations/vkusvill.py` |
| Инфраструктура | PostgreSQL 15, Docker Compose, CI, Swagger UI | `docker-compose.yml`, `.github/workflows/`, `openapi.yaml` |

## 4. Основные сценарии

| Сценарий | Цепочка компонентов |
|---|---|
| Регистрация и вход | `api/auth.py` → `auth_service` → `users_model` → JWT |
| Каталог и поиск | `api/recipes.py` → `recipe_service` → `recipes_model` → `recipe_presenter` |
| Холодильник | `api/fridge.py` → `fridge_service` → `fridge_model` |
| Рекомендации, baseline | `api/recommendations.py` → `recommendation_service` → аллергены, оценки, `recipes_model` |
| Рекомендации, ML-режим | `recommendation_service` → `smart_recommendation_service` → `ml.engine` → `vectorizer`, `knn`, `allergens` |
| Оценки и профиль предпочтений | `api/ratings.py` → `rating_service` → `ratings_model`, `users_model` |
| Избранное и таймеры | `api/favorites.py`, `api/timers.py` → соответствующие сервисы и модели |
| Корзина ВкусВилла | `api/cart.py` → `cart_service` → `fridge_model`, `recipes_model`, `VkusvillClient` → MCP |
| Импорт данных | `python -m app.importer` → `source`, `povarenok`, `pages`, `enrich` → `recipes_model` |

## 5. Паттерны, которые уже есть

| Паттерн | Где | Роль |
|---|---|---|
| Фабрика приложения (App Factory) | `create_app` в `backend/app/__init__.py` | собирает настройки, БД, лимитер и blueprints в одном месте |
| Blueprint | `backend/app/api/__init__.py` и модули `api/*.py` | один модуль на область API, адреса совпадают с `openapi.yaml` |
| Фасад | `Database` в `backend/app/db.py` | прячет пул, транзакции, `commit`/`rollback` |
| Адаптер | `VkusvillClient` в `backend/app/integrations/vkusvill.py` | прячет JSON-RPC, заголовки и формат ответа MCP |
| Стратегия (неявная) | `encode_texts`, `_score_candidates`, выбор baseline/ML | разные алгоритмы за одним интерфейсом, выбор по настройке |
| Строитель (неявный) | `build_cart` | пошагово собирает ответ корзины из рецепта, холодильника и каталога |
| DTO и сериализаторы | `backend/app/serializers.py`, `recipe_presenter.py` | приводят строки БД к форме ответа API |
| Внедрение зависимостей через контейнер | `app.extensions["db"]`, `context.get_db`, `get_settings` | доступ к общим объектам без глобальных переменных |

Часть паттернов присутствует неявно: выбор стратегии зашит в `if`, строитель – в одну
функцию, а зависимости берутся из контейнера приложения. Практика 6 делает эти решения
явными и проверяемыми.

## 6. Архитектурные решения и ограничения

1. **Монолит с одним процессом API.** Простое развёртывание и отладка, но лимитер
   запросов и кэш поиска живут в памяти процесса и не общие для нескольких реплик.
2. **PostgreSQL – источник истины.** `schema.sql` описывает схему с нуля, миграции
   `backend/migrations` обновляют существующую базу, `AUTO_INIT_SCHEMA` применяет схему
   при старте.
3. **Контракт API зафиксирован.** `openapi.yaml` и `tests/test_openapi_contract.py`
   проверяют совпадение маршрутов, схем и параметров; модернизация не меняет ни адреса,
   ни поля JSON.
4. **Необязательные подсистемы выключены по умолчанию.** `SMART_RECOMMENDATIONS_ENABLED`
   и `VKUSVILL_MCP_ENABLED` не влияют на свежую установку и на CI; при сбое ML есть
   откат на baseline, при сбое MCP – понятная ошибка 502/503.
5. **Внешний MCP без OAuth.** Доступны поиск товаров и ссылка на корзину; персональные
   скидки, наличие по адресу и история заказов не используются.
6. **Легаси-маршруты.** `POST /recipes` и `POST /user_preferences` остаются без токена,
   как зафиксировано в `openapi.yaml`; это осознанное ограничение учебного проекта.

## 7. Связь с практикой 6

- Часть 1 (эта схема) одинакова для всех отчётов, каждый участник показывает на ней
  свой компонент.
- Часть 2 – разбор по SOLID в `solid.md`, с указанием, какое нарушение исправляет его
  вариант.
- Часть 3 – модернизация: фабрика импортёра, стратегии ранжирования, LSP для
  векторизаторов, DIP для корзины, фасад профиля, цепочка валидации. Варианты 2, 3 и 9
  выполняются отдельно и описаны в сводном отчёте.

Исходники схемы: `docs/pract6/diagrams/architecture.dot` (Graphviz) и
`docs/pract6/diagrams/architecture.svg`.
