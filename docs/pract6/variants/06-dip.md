# Вариант 6. Инверсия зависимостей в корзине (DIP)

**Участник:** Журавлев Владислав. **Ветка:** `refactor/pract6-dip`.
**Файлы:** `backend/app/ports.py`, `backend/app/services/cart_service.py`,
`backend/app/api/cart.py`, `backend/app/integrations/vkusvill.py`,
`backend/tests/test_cart_ports.py`, `backend/tests/test_cart_link.py`.

## 1. Что было

`cart_service.build_cart` сам создавал конкретный клиент MCP и ловил его конкретную
ошибку:

```python
from ..integrations.vkusvill import VkusvillClient, VkusvillError
...
mcp = client or VkusvillClient(settings.vkusvill_mcp_url, timeout=...)
...
except VkusvillError as exc:
    raise BadGateway("Vkusvill MCP did not answer the search") from exc
```

Проблемы:

1. Бизнес-логика корзины (что считать недостающим, сколько упаковок взять, как собрать
   ответ) зависела от транспорта MCP.
2. Замена провайдера товаров или добавление второго магазина требовали правки сервиса.
3. Тесты подменяли `VkusvillClient` через `monkeypatch` внутри модуля сервиса, то есть
   проверяли реализацию, а не контракт.
4. Ошибка транспорта была единственным типом, который понимал сервис; второй адаптер
   пришлось бы добавлять в `except`.

## 2. Что сделано

1. Новый `app/ports.py`:
   - `ProductCatalog` – протокол с двумя методами, которые реально нужны корзине:
     `search(query, limit)` и `cart_link(products)`;
   - `CatalogError` – общая ошибка порта.
2. `VkusvillClient` остаётся адаптером, а `VkusvillError` стал подклассом
   `CatalogError`, поэтому старые тесты и обработчики продолжают работать.
3. `cart_service.build_cart` принимает обязательный `catalog: ProductCatalog` и ловит
   только `CatalogError`. Ни `VkusvillClient`, ни URL, ни таймаут сервис не знает.
4. `api/cart.py` – точка сборки: создаёт `VkusvillClient` из настроек и передаёт его в
   сервис. Это единственное место, где сервис встречается с конкретным адаптером.
5. Тесты: `test_cart_link.py` подменяет адаптер в точке сборки, а новый
   `test_cart_ports.py` передаёт в сервис второй, полностью независимый адаптер
   `InMemoryCatalog` без сети и MCP.

```python
# app/api/cart.py, точка сборки
catalog = VkusvillClient(settings.vkusvill_mcp_url, timeout=settings.vkusvill_mcp_timeout)
answer = cart_service.build_cart(
    get_db(), current_user_id(), payload, settings, catalog=catalog
)
```

```python
# app/services/cart_service.py, бизнес-логика
def build_cart(db, user_id, payload, settings, *, catalog: ProductCatalog) -> dict:
    ...
    found = catalog.search(str(item["name"]), limit=3)
```

## 3. Почему это DIP

Высокоуровневый модуль (сервис корзины) больше не импортирует низкоуровневый
(HTTP-клиент MCP). Оба зависят от абстракции `ProductCatalog`: сервис вызывает методы
порта, адаптер их реализует, а выбор адаптера остаётся в точке сборки. Ошибки тоже
приведены к общему типу `CatalogError`, поэтому второй провайдер не потребует нового
`except`.

Дополнительно это усиливает ISP: порт содержит только два метода, а не весь
`VkusvillClient` с кэшем, JSON-RPC и таймаутами.

## 4. Тесты

- `test_vkusvill_client_satisfies_the_product_catalog_port` – структурная проверка
  адаптера через `isinstance` с `runtime_checkable` протоколом.
- `test_vkusvill_error_is_a_catalog_error` – ошибка адаптера совместима с портом.
- `test_build_cart_works_with_any_catalog` – сервис собирает корзину с
  `InMemoryCatalog`, проверяются поисковые запросы, товары и ссылка.
- Старые тесты `test_cart_link.py` проходят с подменой адаптера в точке сборки;
  сценарии 401/404/400/502/503 и количества упаковок не изменились.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Импортов конкретного клиента в сервисе | 1 | 0 |
| Типов ошибок, которые ловит сервис | `VkusvillError` | `CatalogError` |
| Мест выбора провайдера | сервис | `api/cart.py` |
| Адаптеров в тестах | monkeypatch класса | фейк, переданный в порт |

Технический долг участка: второй провайдер товаров требовал правки сервиса и его
`except`, около 2–3 часов; после выноса порта – новый класс адаптера на 30–60 минут и
точка сборки в одном месте.
