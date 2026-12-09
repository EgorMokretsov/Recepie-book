# Вариант 1. Фабрика импортёра

**Участник:** Волков Михаил. **Ветка:** `refactor/pract6-factory`.
**Файлы:** `backend/app/importer/cli.py`, `backend/app/importer/jobs.py`,
`backend/app/importer/constants.py`, `backend/tests/test_importer_jobs.py`.

## 1. Что было

`main()` в `cli.py` занимал около 80 строк и сам выбирал режим работы:

```python
if args.url:
    return _parse_urls(args)
...
if args.normalize_quantities:
    if not settings.database_url:
        return EXIT_CONFIGURATION
    database = Database(...)
    updated = backfill_quantities(database)
    return EXIT_OK

if args.enrich:
    if not settings.database_url:
        return EXIT_CONFIGURATION
    database = Database(...)
    ...
```

Проблемы:

1. Четыре режима перемешаны в одной функции, у каждого своя проверка `DATABASE_URL`,
   своё создание пула и свой `finally`.
2. Новый режим требует правки `main()` в нескольких местах, то есть нарушает OCP.
3. Режимы нельзя протестировать по отдельности: тест вынужден вызывать `cli.main` и
   поднимать всё окружение.
4. `cli.py` знал про парсеры, обогащение, нормализацию и скачивание одновременно.

## 2. Что сделано

1. `constants.py` – коды возврата и общие константы, чтобы `cli` и `jobs` не зависели
   друг от друга циклически.
2. `jobs.py` – базовый `ImporterJob` с единственным методом `run()` и четыре
   реализации: `UrlParseJob`, `NormalizeQuantitiesJob`, `EnrichJob`,
   `DatasetImportJob`. Общая настройка пула вынесена в `_open_database`.
3. `JobFactory` выбирает job по аргументам; порядок проверок сохранён: URL, нормализация,
   обогащение, импорт датасета.
4. `main()` сократился до пяти строк: разобрать аргументы, создать настройки, получить
   job, вернуть его код.

```python
class JobFactory:
    def create(self, args: argparse.Namespace) -> ImporterJob:
        if args.url:
            return UrlParseJob(args, self._settings)
        if args.normalize_quantities:
            return NormalizeQuantitiesJob(args, self._settings)
        if args.enrich:
            return EnrichJob(args, self._settings)
        return DatasetImportJob(args, self._settings)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = Settings.from_env()
    _configure_logging(settings.log_level)
    return JobFactory(settings).create(args).run()
```

## 3. Почему это фабрика

`JobFactory` инкапсулирует выбор класса и его создание. Вызывающий код (`main`) знает
только абстракцию `ImporterJob.run()`. Добавление режима `--export` сводится к новому
классу `ExportJob` и одной строке в фабрике; `main` и остальные job не меняются.

## 4. Тесты

Новый файл `tests/test_importer_jobs.py`:

- параметризованная проверка, что каждый набор аргументов даёт свой класс job;
- приоритет `--url` над остальными режимами;
- отсутствие `DATABASE_URL` для нормализации, обогащения и импорта возвращает
  `EXIT_CONFIGURATION`;
- URL-job вызывает парсер для каждого адреса и возвращает `EXIT_OK`;
- ошибка страницы (`PageError`) даёт `EXIT_FAILED`;
- две фабрики с разными настройками не делят состояние.

Старые тесты CLI (`tests/test_importer_povarenok.py`) не изменялись и остались зелёными:
поведение `python -m app.importer` на тех же аргументах прежнее.

## 5. Эффект

| Показатель | До | После |
|---|---|---|
| Длина `main()` | около 80 строк | 5 строк |
| Ветвлений режимов в одном теле | 4 | 0 |
| Классов-режимов | нет | 4 |
| Точек правки при новом режиме | `main()` и импорты | новый класс + строка фабрики |

Технический долг участка: добавление режима занимало 30–40 минут и требовало понимания
всех четырёх веток; после выноса – 10–15 минут, потому что новый класс изолирован.
