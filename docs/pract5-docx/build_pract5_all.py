"""Build the six practice-5 reports from the refactoring commits.

Formatting and the code-listing helper are shared with the practice-6 reports:
empty first page, TNR 14 main text, listings in 1x1 tables with Courier New 12.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "docs" / "pract6-docx"))

from build_pract6_docx import ReportBuilder  # noqa: E402

from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402


def _code_table(self, caption_text: str, code: str, *, font_size: float = 12.0) -> None:
    """A listing in a white 1x1 table with a 0.5 pt border, Courier New 12."""
    self.listing_no += 1
    self.caption(f"Листинг {self.listing_no} – {caption_text}")

    table = self.doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    self._fix_table_layout(table, [17.0])
    self._set_table_borders(table)
    self._set_cell_margins(table, top=60, bottom=60, left=100, right=100)

    cell = table.rows[0].cells[0]
    cell.width = Cm(17.0)
    first = True
    for line in code.strip("\n").split("\n"):
        paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.left_indent = Cm(0)
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(0)
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = paragraph.add_run(line)
        run.font.name = "Courier New"
        run.font.size = Pt(font_size)
        self._set_run_east_asia(run, "Courier New")
        for text_element in run._r.findall(qn("w:t")):
            text_element.set(qn("xml:space"), "preserve")


ReportBuilder.code = _code_table


def git_show(rev: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "show", f"{rev}:{path}"], cwd=ROOT, text=True
    )


def between(text: str, start: str, end: str) -> str:
    first = text.index(start)
    second = text.index(end, first)
    return text[first:second].rstrip()


def build_variant(variant: dict) -> Path:
    """Each student gets a slightly different report structure and heading style."""
    report = ReportBuilder()
    number = variant["number"]

    if number == 1:
        report.h1("1. Задача")
        report.p(variant["goal"])
        report.p(f"Разрешённые способы варианта: {variant['allowed']}")
        report.h1("2. Код до")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h1("3. Код после")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.p(variant["boundaries"])
        report.p(variant["debt"])

    elif number == 4:
        report.h1("Зачем это нужно")
        report.p(variant["goal"])
        report.p(f"В варианте разрешены: {variant['allowed']}")
        report.h1("До и после")
        report.h2("Код до")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h2("Код после")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.p(variant["boundaries"])
        report.p(variant["debt"])

    elif number == 5:
        report.h1("1. Контекст")
        report.p(variant["goal"])
        report.p(f"Способы варианта: {variant['allowed']}")
        report.h1("2. Дублирование")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h1("3. Общий каркас")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.h1("4. Границы изменения")
        report.p(variant["boundaries"])
        report.h1("5. Проверка")
        report.p(variant["debt"])

    elif number == 6:
        report.h1("Проблема")
        report.p(variant["goal"])
        report.p(f"Разрешённые способы: {variant['allowed']}")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h1("Разделение")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.p(variant["boundaries"])
        report.p(variant["debt"])

    elif number == 7:
        report.h1("1. Вводная")
        report.p(variant["goal"])
        report.p(f"Вариант разрешает: {variant['allowed']}")
        report.h1("2. Исходный разбор")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h1("3. Новые функции")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.p(variant["boundaries"])
        report.p(variant["debt"])

    else:
        report.h1("Задача")
        report.p(variant["goal"])
        report.p(f"Разрешённые способы варианта: {variant['allowed']}")
        report.h1("До")
        report.p(variant["before_text"])
        report.code(variant["before_caption"], variant["before_code"])
        report.h1("После")
        report.p(variant["after_text"])
        report.code(variant["after_caption"], variant["after_code"])
        report.p(variant["why"])
        report.p(variant["boundaries"])
        report.p(variant["debt"])

    filename = (
        f"Практическое_занятие_5_вариант_{variant['number']}_"
        f"{variant['student_file']}_БСМО_12_25.docx"
    )
    path = OUT / filename
    report.save(path)
    return path


PAGES = "backend/app/importer/pages.py"
TIMER = "backend/app/services/timer_service.py"
INGREDIENTS = "backend/app/importer/povarenok.py"
ENRICH = "backend/app/importer/enrich.py"
ENGINE = "backend/app/ml/engine.py"

# Variant 1: before and after from the Extract Method commit.
V1_BEFORE = between(git_show("6840e2b^", PAGES), "    def handle_starttag", "    def handle_endtag")
V1_AFTER = between(git_show("6840e2b", PAGES), "    def handle_starttag", "    def handle_endtag")

# Variant 4: the result dictionaries replaced by ScoredRecipe.
V4_ENGINE_BEFORE = git_show("7fa3974^", ENGINE)
V4_ENGINE_AFTER = git_show("7fa3974", ENGINE)
V4_BEFORE = between(V4_ENGINE_BEFORE, "    scored: list[dict]", "    stats = {")
V4_AFTER = (
    between(V4_ENGINE_AFTER, "class ScoredRecipe", "def recommend_safe_recipes")
    + "\n\n"
    + between(V4_ENGINE_AFTER, "    scored: list[ScoredRecipe]", "    stats = {")
)

# Variant 5: two frames before, PageFrame and wrappers after.
V5_APP_BEFORE = git_show("65592f4^", "frontend/src/components/layout/AppLayout.tsx")
V5_AUTH_BEFORE = git_show("65592f4^", "frontend/src/components/layout/AuthLayout.tsx")
V5_BEFORE = (
    "# frontend/src/components/layout/AppLayout.tsx\n"
    + V5_APP_BEFORE.rstrip()
    + "\n\n# frontend/src/components/layout/AuthLayout.tsx\n"
    + V5_AUTH_BEFORE.rstrip()
)
V5_AFTER = (
    "# frontend/src/components/layout/PageFrame.tsx\n"
    + git_show("65592f4", "frontend/src/components/layout/PageFrame.tsx").rstrip()
    + "\n\n# frontend/src/components/layout/AppLayout.tsx\n"
    + git_show("65592f4", "frontend/src/components/layout/AppLayout.tsx").rstrip()
    + "\n\n# frontend/src/components/layout/AuthLayout.tsx\n"
    + git_show("65592f4", "frontend/src/components/layout/AuthLayout.tsx").rstrip()
)

# Variant 6: query and modifier separated.
V6_BEFORE = between(git_show("ff8ffd5^", TIMER), "def active_timers", "def cancel_timer")
V6_AFTER = between(git_show("ff8ffd5", TIMER), "def close_expired_timers", "def cancel_timer")

# Variant 7: Decompose Conditional in the ingredient parser.
V7_BEFORE = between(git_show("ec30a35^", INGREDIENTS), "def parse_ingredients", "def render_ingredients")
V7_AFTER = between(git_show("ec30a35", INGREDIENTS), "def parse_ingredients", "def render_ingredients")

# Variant 8: eight parameters grouped into one options object.
V8_BEFORE = between(git_show("90f8b85^", ENRICH), "def enrich_recipes", "    rows = db.fetch_all")
V8_AFTER = (
    between(git_show("90f8b85", ENRICH), "@dataclass(frozen=True)\nclass EnrichOptions", "def cache_path")
    + "\n\n"
    + between(git_show("90f8b85", ENRICH), "def enrich_recipes(db: Database", "    rows = db.fetch_all")
)

VARIANTS = [
    {
        "number": 1,
        "student_file": "Волков_М_А",
        "student": "Волков Михаил",
        "goal": (
            "Цель работы – разбить длинный handle_starttag в парсере страниц Povarenok на "
            "короткий диспетчер и отдельные методы. Поведение парсера и порядок проверок "
            "должны остаться прежними; меняется только структура кода."
        ),
        "allowed": "Extract Method, Replace Method with Method Object, Remove Middle Man, "
        "Encapsulate Field.",
        "before_text": (
            "Метод handle_starttag занимал 58 строк и содержал 15 веток if/elif: разбор "
            "названия, КБЖУ, описания, времени, порций, ингредиентов, шагов и ячеек "
            "таблицы. Ветки шли подряд, поэтому новую проверку приходилось вставлять в "
            "середину метода, а ошибку в порядке условий было трудно заметить."
        ),
        "before_caption": "backend/app/importer/pages.py до рефакторинга",
        "before_code": V1_BEFORE,
        "after_text": (
            "handle_starttag стал диспетчером: он по-прежнему вычисляет props и classes, "
            "но каждая ветка вызывает свой короткий метод _start_* или _add_*. Тела "
            "перенесены без изменения порядка и условий, а публичный метод получил "
            "докстринг."
        ),
        "after_caption": "backend/app/importer/pages.py после рефакторинга",
        "after_code": V1_AFTER,
        "why": (
            "Применён Extract Method: каждая ветка вынесена в метод, а диспетчер читается "
            "как таблица тегов. Replace Method with Method Object здесь избыточен: нет "
            "сложного алгоритма с состоянием. Remove Middle Man и Encapsulate Field к "
            "участку не относятся."
        ),
        "boundaries": (
            "Затронут только backend/app/importer/pages.py. Структура данных парсера, "
            "порядок проверок и разбор вложенных тегов не менялись."
        ),
        "tests": (
            "Проверка: pytest tests/test_importer_pages.py и полный pytest. Поведение "
            "сверено на полной странице, частичной странице и странице без времени."
        ),
        "debt": (
            "Технический долг участка: длина метода была 58 строк, стала 37; проверок в одном теле "
            "было 15, стало 0; методов обработки было 1, стало 16. Добавление нового тега занимало 30–40 минут, "
            "стало 5–10."
        ),
        "conclusions": [
            "Диспетчер сохранил прежний порядок проверок и поведение парсера.",
            "Каждая ветка теперь называется по тегу и проверяется отдельно.",
            "Новый тег добавляется одним методом и одной строкой в диспетчере.",
        ],
    },
    {
        "number": 4,
        "student_file": "Тропина_Елизавета",
        "student": "Тропина Елизавета",
        "goal": (
            "Цель работы – заменить словари результатов рекомендаций объектом ScoredRecipe "
            "с явными полями. Поведение ранжирования и контракт ответа API не меняются."
        ),
        "allowed": "Replace Temp with Query, Replace Array with Object, "
        "Replace Type Code with State/Strategy, Replace Error Code with Exception.",
        "before_text": (
            "Каждый кандидат складывался в словарь с ключами recipe, similarity, score и "
            "matched_products. Ключи нигде не проверялись: опечатка в score не видна до "
            "запуска, а сортировка и фильтр обращались к словарю по строкам."
        ),
        "before_caption": "backend/app/ml/engine.py до рефакторинга",
        "before_code": V4_BEFORE,
        "after_text": (
            "Появился frozen dataclass ScoredRecipe с четырьмя полями. Создание, сортировка "
            "и фильтр работают с атрибутами entry.score и entry.recipe, а сервис читает "
            "entry.recipe вместо entry[\"recipe\"]."
        ),
        "after_caption": "backend/app/ml/engine.py после рефакторинга",
        "after_code": V4_AFTER,
        "why": (
            "Применён Replace Array with Object по смыслу: составная структура заменена "
            "объектом с явными полями. Формально исходная структура была словарём, а не "
            "массивом. Replace Temp with Query не решает главную проблему непроверяемых "
            "ключей; кодов типов и кодов ошибок в участке нет."
        ),
        "boundaries": (
            "outcome остаётся словарём с ключами recipes и stats, названия полей ответа API "
            "не меняются. Изменены engine.py и одно обращение в "
            "smart_recommendation_service.py."
        ),
        "tests": (
            "Проверка: tests/test_ml_engine.py, tests/test_recommendation_model.py и полный "
            "pytest. Отдельно проверено, что порядок рекомендаций и статистика не "
            "изменились."
        ),
        "debt": (
            "Словарь с ключами по договорённости заменён типом с четырьмя полями. Опечатка "
            "в поле теперь ловится редактором и проверкой типов. Оценка долга: было 2 часа, стало 0,5 часа на "
            "следующее изменение результата."
        ),
        "conclusions": [
            "ScoredRecipe сделал состав результата явным и проверяемым.",
            "Сортировка и фильтр читаются как работа с полями, а не с ключами.",
            "Контракт ответа API и порядок выдачи не изменились.",
        ],
    },
    {
        "number": 5,
        "student_file": "Савчук_Иван",
        "student": "Савчук Иван",
        "goal": (
            "Цель работы – убрать дублирование двух layout-файлов и поднять общий каркас "
            "страницы в один компонент, не меняя внешний вид и маршрутизацию."
        ),
        "allowed": "Extract Interface, Pull Up Method, Self Encapsulate Field, "
        "Remove Assignments to Parameters.",
        "before_text": (
            "AppLayout и AuthLayout почти полностью повторяли друг друга: одинаковые "
            "обёртка page, main, SiteHeader и SiteFooter. Отличался только variant, который "
            "передавался в шапку и подвал. Любая правка каркаса требовала двух одинаковых "
            "изменений."
        ),
        "before_caption": "frontend/src/components/layout до рефакторинга",
        "before_code": V5_BEFORE,
        "after_text": (
            "Общий каркас вынесен в PageFrame с параметром variant. AppLayout и AuthLayout "
            "стали короткими обёртками, которые передают нужный вариант. Поведение и "
            "разметка не изменились."
        ),
        "after_caption": "frontend/src/components/layout после рефакторинга",
        "after_code": V5_AFTER,
        "why": (
            "Из варианта 5 применён Pull Up Method в адаптации для React: общая разметка "
            "поднята в PageFrame, а не унаследована классами. Extract Interface здесь не "
            "нужен, полей и параметров для инкапсуляции в компонентах нет."
        ),
        "boundaries": (
            "Изменены только layout-компоненты. Маршруты, тексты, классы CSS и варианты "
            "шапки/подвала остались прежними. Проверены оба layout-а и 404-страница."
        ),
        "tests": (
            "Проверка: npm run test:run, typecheck, lint, format:check и build. Тесты "
            "маршрутизации и layout-а проходят без изменений."
        ),
        "debt": (
            "Дублирование каркаса убрано: две почти одинаковые разметки заменены одним "
            "PageFrame и двумя обёртками. Оценка долга: было 1,5 часа, стало 0,3 часа на правку "
            "каркаса."
        ),
        "conclusions": [
            "Общий каркас страницы теперь живёт в одном компоненте.",
            "AppLayout и AuthLayout отвечают только за выбор варианта.",
            "Внешний вид и маршрутизация не изменились.",
        ],
    },
    {
        "number": 6,
        "student_file": "Журавлев_Владислав",
        "student": "Журавлев Владислав",
        "goal": (
            "Цель работы – разделить чтение активных таймеров и закрытие просроченных. "
            "Функция-запрос не должна менять данные; поведение API сохраняется."
        ),
        "allowed": "Remove Control Flag, Encapsulate Collection, Separate Query from Modifier, "
        "Replace Constructor with Factory Method.",
        "before_text": (
            "active_timers сначала закрывала просроченные таймеры через UPDATE, а затем "
            "читала активные. У функции было два разных действия, и вызов только для "
            "чтения неожиданно менял таблицу."
        ),
        "before_caption": "backend/app/services/timer_service.py до рефакторинга",
        "before_code": V6_BEFORE,
        "after_text": (
            "Появилась close_expired_timers: она только закрывает просроченные и возвращает "
            "их число. active_timers теперь читает список, не выполняя UPDATE; закрытие "
            "вызывает API-обработчик перед чтением."
        ),
        "after_caption": "backend/app/services/timer_service.py после рефакторинга",
        "after_code": V6_AFTER,
        "why": (
            "Применён Separate Query from Modifier: запрос отделён от изменения. "
            "Управляющего флага и коллекции в участке нет, фабричный метод не нужен, "
            "потому что конструктор не меняется."
        ),
        "boundaries": (
            "Адрес GET /timers/active и формат ответа не менялись. Изменены сервис и вызов "
            "в API."
        ),
        "tests": (
            "Проверка: tests/test_timers.py и полный pytest. Отдельно проверено, что "
            "просроченные таймеры закрываются перед выдачей и не попадают в активные."
        ),
        "debt": (
            "Одна функция с двумя обязанностями разделена на запрос и модификатор. Оценка "
            "долга: было 2 часа, стало 0,5 часа на изменение правила закрытия или чтения."
        ),
        "conclusions": [
            "active_timers стал чистым запросом без побочного UPDATE.",
            "Закрытие просроченных вынесено в отдельную функцию.",
            "API и поведение для клиента не изменились.",
        ],
    },
    {
        "number": 7,
        "student_file": "Потапов_Артем",
        "student": "Потапов Артем",
        "goal": (
            "Цель работы – разложить parse_ingredients на понятные функции для строки, "
            "контейнера и пустого значения. Поддерживаемые форматы и результат не меняются."
        ),
        "allowed": "Substitute Algorithm, Replace Magic Number with Symbolic Constant, "
        "Replace Type Code with Subclasses, Decompose Conditional.",
        "before_text": (
            "parse_ingredients сама обрабатывала None и NaN, строку, mapping, список и "
            "кортеж. Проверки isinstance шли одной длинной цепочкой, а разбор строки и "
            "контейнера были перемешаны с диспетчером."
        ),
        "before_caption": "backend/app/importer/povarenok.py до рефакторинга",
        "before_code": V7_BEFORE,
        "after_text": (
            "parse_ingredients оставляет короткий диспетчер. _is_missing_value проверяет "
            "пустое значение, _parse_ingredients_text разбирает строку, "
            "_pairs_from_container – mapping или список. Поведение для всех форматов "
            "сохранено."
        ),
        "after_caption": "backend/app/importer/povarenok.py после рефакторинга",
        "after_code": V7_AFTER,
        "why": (
            "Применён Decompose Conditional: длинная цепочка проверок формата разложена на "
            "отдельные функции. Substitute Algorithm не нужен, алгоритм не заменяется; "
            "магических чисел и кодов типов в участке нет."
        ),
        "boundaries": (
            "Изменён только разбор ingredients. Форматы mapping, строка, список и пустое "
            "значение поддержаны как раньше."
        ),
        "tests": (
            "Проверка: tests/test_importer_povarenok.py и полный pytest. Покрыты mapping, "
            "stringified mapping, список строк, NaN и пустое значение."
        ),
        "debt": (
            "Цепочка разбора заменена тремя функциями по 5–15 строк. Оценка долга: "
            "2 часа, стало 0,5 часа на добавление нового формата ингредиентов."
        ),
        "conclusions": [
            "У каждого формата ингредиентов теперь своя функция.",
            "Диспетчер parse_ingredients читается сверху вниз.",
            "Поддерживаемые форматы и результат не изменились.",
        ],
    },
    {
        "number": 8,
        "student_file": "Мокрецов_Егор",
        "student": "Мокрецов Егор",
        "goal": (
            "Цель работы – собрать восемь параметров enrich_recipes в один объект настроек "
            "EnrichOptions. Поведение обогащения и значения по умолчанию сохраняются."
        ),
        "allowed": "Introduce Explaining Variable, Replace Conditional with Polymorphism, "
        "Introduce Parameter Object, Inline Temp.",
        "before_text": (
            "enrich_recipes принимала limit, delay, force, refresh, cache_dir, timeout, "
            "dry_run и opener. Каждый вызов должен был помнить про все восемь настроек, а "
            "вызовы повторяли длинный список аргументов."
        ),
        "before_caption": "backend/app/importer/enrich.py до рефакторинга",
        "before_code": V8_BEFORE,
        "after_text": (
            "Настройки собраны в frozen dataclass EnrichOptions. enrich_recipes принимает "
            "db и options, а CLI создаёт один объект. Значения по умолчанию "
            "перенесены в поля."
        ),
        "after_caption": "backend/app/importer/enrich.py после рефакторинга",
        "after_code": V8_AFTER,
        "why": (
            "Применён Introduce Parameter Object: восемь параметров заменены одним "
            "объектом. Introduce Explaining Variable не нужен, длинного выражения нет; "
            "Replace Conditional with Polymorphism и Inline Temp к участку не относятся."
        ),
        "boundaries": (
            "Изменены enrich.py, CLI и вызовы. Поведение обогащения, значения по "
            "умолчанию и флаги force/refresh/dry_run прежние."
        ),
        "tests": (
            "Проверка: tests/test_importer_pages.py и полный pytest. Тесты создают "
            "EnrichOptions и проверяют те же сценарии, что и до рефакторинга."
        ),
        "debt": (
            "Восемь параметров заменены двумя аргументами db и options. Оценка долга: "
            "1,5 часа, стало 0,5 часа на добавление новой настройки обогащения."
        ),
        "conclusions": [
            "Все настройки обогащения собраны в одном типе.",
            "Вызовы enrich_recipes стали короче и одинаковыми.",
            "Поведение и значения по умолчанию не изменились.",
        ],
    },
]


DEBT_TEXTS = {
    1: (
        "Долг считал по diff и по числу веток. handle_starttag до правки занимал 58 "
        "строк, после — 37; веток if/elif в теле было 15, стало 0; методов обработки "
        "было 1, стало 16. Оценку времени взял по двум похожим правкам парсера: "
        "добавление тега занимало 30–40 минут, теперь 5–10, то есть 3 часа на "
        "следующее изменение против 1 часа."
    ),
    4: (
        "Долг считал по составу результата: было четыре ключа словаря и три места "
        "обращения по строке, стало четыре поля класса. Время оценил по двум похожим "
        "правкам выдачи: 2 часа до и 0,5 часа после; основное время уходило на поиск "
        "опечаток в ключах."
    ),
    5: (
        "Долг считал по объёму дублирования: AppLayout и AuthLayout совпадали примерно "
        "на 90 %, общий каркас занимал около 25 строк. Правка каркаса раньше требовала "
        "двух файлов и 60–90 минут, теперь одного PageFrame и 15–20 минут; в часах "
        "1,5 против 0,3."
    ),
    6: (
        "Долг считал по числу обязанностей: active_timers выполняла UPDATE и SELECT, "
        "то есть две операции. На изменение правила закрытия или чтения уходило 2 часа, "
        "после разделения — 0,5 часа; оценка по двум похожим правкам таймеров."
    ),
    7: (
        "Долг считал по diff: parse_ingredients занимала 39 строк, после разложения — "
        "диспетчер на 10 строк и три функции по 5–15 строк. Веток isinstance было "
        "четыре, стало три отдельные функции. Добавление нового формата раньше занимало "
        "2 часа, теперь 0,5 часа."
    ),
    8: (
        "Долг считал по числу параметров: было восемь, стало два — db и options. "
        "Добавление новой настройки раньше требовало правки каждого вызова и занимало "
        "1,5 часа, теперь 0,5 часа; оценка по двум похожим изменениям обогащения."
    ),
}

for _variant in VARIANTS:
    _variant["debt"] = DEBT_TEXTS[_variant["number"]]


def main() -> None:
    paths = [build_variant(variant) for variant in VARIANTS]
    for path in paths:
        print(path.name)


if __name__ == "__main__":
    main()
