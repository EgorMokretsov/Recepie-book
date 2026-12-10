"""Build the practice 6 reports (DOCX) from one source script.

Run with the system interpreter, which has python-docx installed:

    /usr/bin/python3 docs/pract6-docx/build_pract6_docx.py

Formatting follows ``ОФОРМЛЕНИЕ_ПРАКТИК.md``: empty first page, Times New Roman 14,
1.5 line spacing, 1.25 cm first-line indent, justified text, tables with captions and
black borders, page numbers from page 2, only en dashes.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
ARCHITECTURE = ROOT / "docs" / "pract6" / "diagrams" / "architecture.png"

GROUP = "БСМО_12_25"


class ReportBuilder:
    """A small wrapper around python-docx with the required formatting."""

    def __init__(self) -> None:
        self.doc = Document()
        self.table_no = 0
        self.figure_no = 0
        self._setup_page()
        self._setup_styles()
        self._blank_first_page()
        self._setup_footer()

    # ------------------------------------------------------------------ setup
    def _setup_page(self) -> None:
        section = self.doc.sections[0]
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(1.5)

    def _setup_styles(self) -> None:
        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(14)
        self._set_east_asia(normal.element)
        paragraph = normal.paragraph_format
        paragraph.first_line_indent = Cm(1.25)
        paragraph.line_spacing = 1.5
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        for name in ("Heading 1", "Heading 2"):
            style = self.doc.styles[name]
            style.font.name = "Times New Roman"
            style.font.size = Pt(14)
            style.font.bold = True
            style.font.color.rgb = RGBColor(0, 0, 0)
            self._set_east_asia(style.element)
            fmt = style.paragraph_format
            fmt.first_line_indent = Cm(0)
            fmt.line_spacing = 1.5
            fmt.space_before = Pt(10)
            fmt.space_after = Pt(6)
            fmt.keep_with_next = True
            fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER

    @staticmethod
    def _set_east_asia(element) -> None:
        rpr = element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        fonts.set(qn("w:ascii"), "Times New Roman")
        fonts.set(qn("w:hAnsi"), "Times New Roman")
        fonts.set(qn("w:eastAsia"), "Times New Roman")
        fonts.set(qn("w:cs"), "Times New Roman")

    def _blank_first_page(self) -> None:
        self.doc.add_paragraph()
        self.doc.add_page_break()

    def _setup_footer(self) -> None:
        section = self.doc.sections[0]
        section.different_first_page_header_footer = True
        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run()
        self._add_page_field(run)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)

    @staticmethod
    def _add_page_field(run) -> None:
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = "PAGE"
        separate = OxmlElement("w:fldChar")
        separate.set(qn("w:fldCharType"), "separate")
        text = OxmlElement("w:t")
        text.text = "2"
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        for element in (begin, instr, separate, text, end):
            run._r.append(element)

    # --------------------------------------------------------------- content
    def _run(self, paragraph, text: str, *, size: int = 14, bold: bool = False,
             font: str = "Times New Roman"):
        # Backticks mark code in the Markdown sources; the report reads as plain text.
        run = paragraph.add_run(text.replace("`", ""))
        run.font.name = font
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = RGBColor(0, 0, 0)
        self._set_run_east_asia(run, font)
        return run

    @staticmethod
    def _set_run_east_asia(run, font: str) -> None:
        rpr = run._element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        fonts.set(qn("w:ascii"), font)
        fonts.set(qn("w:hAnsi"), font)
        fonts.set(qn("w:eastAsia"), font)
        fonts.set(qn("w:cs"), font)

    def h1(self, text: str) -> None:
        paragraph = self.doc.add_paragraph(style="Heading 1")
        paragraph.paragraph_format.keep_with_next = True
        self._run(paragraph, text, bold=True)

    def h2(self, text: str) -> None:
        paragraph = self.doc.add_paragraph(style="Heading 2")
        paragraph.paragraph_format.keep_with_next = True
        self._run(paragraph, text, bold=True)

    def p(self, text: str, *, indent: bool = True, size: int = 14) -> None:
        paragraph = self.doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(1.25) if indent else Cm(0)
        fmt.line_spacing = 1.5
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(0)
        fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        self._run(paragraph, text, size=size)

    def numbered(self, items: list[str]) -> None:
        for number, text in enumerate(items, start=1):
            paragraph = self.doc.add_paragraph()
            fmt = paragraph.paragraph_format
            fmt.left_indent = Cm(1.25)
            fmt.first_line_indent = Cm(-0.6)
            fmt.line_spacing = 1.5
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(0)
            fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            fmt.tab_stops.add_tab_stop(Cm(1.25))
            self._run(paragraph, f"{number}.\t{text}")

    def caption(self, text: str) -> None:
        paragraph = self.doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.line_spacing = 1.5
        fmt.space_before = Pt(8)
        fmt.space_after = Pt(4)
        fmt.keep_with_next = True
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        self._run(paragraph, text)

    def figure(self, path: Path, caption_text: str, width_cm: float = 15.2) -> None:
        self.figure_no += 1
        self.doc.add_picture(str(path), width=Cm(width_cm))
        picture_paragraph = self.doc.paragraphs[-1]
        picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        picture_paragraph.paragraph_format.first_line_indent = Cm(0)
        picture_paragraph.paragraph_format.space_before = Pt(4)
        picture_paragraph.paragraph_format.space_after = Pt(2)

        paragraph = self.doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(8)
        fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(paragraph, f"Рисунок {self.figure_no} – {caption_text}", size=12)

    def table(
        self,
        caption_text: str,
        headers: list[str],
        rows: list[list[str]],
        widths_cm: list[float],
        *,
        font_size: int = 11,
    ) -> None:
        self.table_no += 1
        self.caption(f"Таблица {self.table_no} – {caption_text}")

        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        self._fix_table_layout(table, widths_cm)
        self._set_table_borders(table)
        self._set_cell_margins(table)

        header = table.rows[0]
        self._repeat_header(header)
        for index, text in enumerate(headers):
            cell = header.cells[index]
            cell.width = Cm(widths_cm[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            self._write_cell(cell, text, font_size, bold=True, center=True)

        for row_data in rows:
            row = table.add_row()
            self._no_split(row)
            for index, text in enumerate(row_data):
                cell = row.cells[index]
                cell.width = Cm(widths_cm[index])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                self._write_cell(cell, text, font_size)

    def _write_cell(self, cell, text: str, font_size: int, *, bold: bool = False,
                    center: bool = False) -> None:
        paragraph = cell.paragraphs[0]
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(0)
        fmt.alignment = (
            WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        )
        self._run(paragraph, text, size=font_size, bold=bold)

    def code(self, caption_text: str, code: str, *, font_size: float = 10.5) -> None:
        self.table_no += 1
        self.caption(f"Таблица {self.table_no} – {caption_text}")

        table = self.doc.add_table(rows=1, cols=1)
        table.style = "Table Grid"
        table.autofit = False
        self._fix_table_layout(table, [17.0])
        self._set_table_borders(table)
        self._set_cell_margins(table, top=60, bottom=60, left=110, right=110)

        self._no_split(table.rows[0])
        cell = table.rows[0].cells[0]
        cell.width = Cm(17.0)
        paragraph = cell.paragraphs[0]
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(0)
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT

        lines = code.strip("\n").split("\n")
        for index, line in enumerate(lines):
            if index:
                paragraph.add_run().add_break()
            run = paragraph.add_run(line)
            run.font.name = "Consolas"
            run.font.size = Pt(font_size)
            self._set_run_east_asia(run, "Consolas")
            for text_element in run._r.findall(qn("w:t")):
                text_element.set(qn("xml:space"), "preserve")

    def _fix_table_layout(self, table, widths_cm: list[float]) -> None:
        table_pr = table._tbl.tblPr
        for tag in ("w:tblW", "w:tblLayout"):
            for element in table_pr.findall(qn(tag)):
                table_pr.remove(element)

        total = int(sum(widths_cm) * 567)
        width = OxmlElement("w:tblW")
        width.set(qn("w:w"), str(total))
        width.set(qn("w:type"), "dxa")
        table_pr.append(width)

        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        table_pr.append(layout)

        for grid_col, value in zip(table._tbl.tblGrid.gridCol_lst, widths_cm):
            grid_col.set(qn("w:w"), str(int(value * 567)))

    @staticmethod
    def _set_table_borders(table) -> None:
        table_pr = table._tbl.tblPr
        old = table_pr.find(qn("w:tblBorders"))
        if old is not None:
            table_pr.remove(old)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            element = OxmlElement(f"w:{edge}")
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), "4")
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), "000000")
            borders.append(element)
        table_pr.append(borders)

    @staticmethod
    def _set_cell_margins(table, *, top: int = 15, bottom: int = 15,
                          left: int = 60, right: int = 60) -> None:
        table_pr = table._tbl.tblPr
        old = table_pr.find(qn("w:tblCellMar"))
        if old is not None:
            table_pr.remove(old)
        margins = OxmlElement("w:tblCellMar")
        for edge, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
            element = OxmlElement(f"w:{edge}")
            element.set(qn("w:w"), str(value))
            element.set(qn("w:type"), "dxa")
            margins.append(element)
        table_pr.append(margins)

    @staticmethod
    def _repeat_header(row) -> None:
        properties = row._tr.get_or_add_trPr()
        header = OxmlElement("w:tblHeader")
        header.set(qn("w:val"), "true")
        properties.append(header)
        properties.append(OxmlElement("w:cantSplit"))

    @staticmethod
    def _no_split(row) -> None:
        properties = row._tr.get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))

    def save(self, path: Path) -> None:
        self.doc.save(str(path))


# ---------------------------------------------------------------------------
# Common sections
# ---------------------------------------------------------------------------

COMPONENT_ROWS = [
    [
        "Клиент",
        "React SPA: экраны, роутинг, AuthContext, API-клиент",
        "frontend/src/App.tsx, app/routes.ts, api/, auth/",
    ],
    [
        "HTTP-слой",
        "Flask app factory, 12 blueprints, JWT, лимитер, обработчики ошибок",
        "backend/app/__init__.py, api/, security.py, errors.py",
    ],
    [
        "Сервисы",
        "рецепты, холодильник, избранное, оценки, таймеры, рекомендации, корзина",
        "backend/app/services/",
    ],
    [
        "Данные",
        "модели с параметризованным SQL, Database (пул и транзакции)",
        "backend/app/models/, db.py",
    ],
    [
        "ML",
        "предобработка, векторизация, TF-IDF, KNN, аллергены",
        "backend/app/ml/",
    ],
    [
        "Импортёр и интеграция",
        "CLI импортёра, парсеры, MCP-клиент ВкусВилла",
        "backend/app/importer/, integrations/vkusvill.py",
    ],
    [
        "Инфраструктура",
        "PostgreSQL 15, Docker Compose, CI, Swagger UI",
        "docker-compose.yml, .github/workflows/, openapi.yaml",
    ],
]

PATTERN_ROWS = [
    ["Фабрика приложения", "create_app в backend/app/__init__.py", "собирает настройки, БД и blueprints"],
    ["Blueprint", "backend/app/api/", "один модуль на область API"],
    ["Фасад", "Database в backend/app/db.py", "прячет пул и транзакции"],
    ["Адаптер", "VkusvillClient", "прячет JSON-RPC MCP"],
    ["Стратегия (неявная)", "encode_texts, _score_candidates", "выбор алгоритма по настройке"],
    ["Строитель (неявный)", "build_cart", "пошаговая сборка ответа корзины"],
]

SOLID_ROWS = [
    [
        "SRP",
        "Соблюдается в целом",
        "blueprints тонкие, SQL в моделях; в сервисах рекомендаций и корзины смешаны расчёт, фильтрация и формат ответа",
    ],
    [
        "OCP",
        "Частично",
        "новый endpoint расширяет систему, но новый алгоритм или режим импортёра требует правки if",
    ],
    [
        "LSP",
        "Соблюдается в целом",
        "иерархия ApiError корректна; бэкенды векторизатора требуют от клиента знания типа вектора",
    ],
    [
        "ISP",
        "Частично",
        "нет узких интерфейсов: сервисы принимают весь Database и весь Settings",
    ],
    [
        "DIP",
        "Частично",
        "сборка в create_app, но корзина создаёт конкретный клиент, сервисы импортируют конкретные модули",
    ],
]


def add_common_architecture(builder: ReportBuilder) -> None:
    builder.h1("2. Архитектура приложения")
    builder.h2("2.1. Компоненты и связи")
    builder.p(
        "Recepie-book собран как один монолит. Браузерный клиент на React ходит в "
        "Flask API по JSON. API передаёт запрос сервисам, сервисы работают с моделями "
        "и Database, ниже лежит PostgreSQL. ML-подсистема и импортёр запускаются "
        "отдельно, ВкусВилл подключается через MCP-клиент. Рисунок 1 показывает, как "
        "эти блоки связаны."
    )
    builder.table(
        "Компоненты приложения",
        ["Слой", "Что делает", "Файлы"],
        COMPONENT_ROWS,
        [3.2, 7.0, 6.8],
        font_size=10.5,
    )
    builder.figure(ARCHITECTURE, "Компоненты Recepie-book и направления зависимостей")
    builder.h2("2.2. Существующие паттерны")
    builder.p(
        "Некоторые паттерны уже видны в коде: create_app собирает приложение, "
        "Database закрывает пул и транзакции, VkusvillClient прячет MCP. Другие "
        "решения остались внутри функций: алгоритм ранжирования выбирается через if, "
        "ответ корзины собирается в build_cart. Такие места и дают материал для "
        "вариантов практики."
    )
    builder.table(
        "Паттерны в текущей архитектуре",
        ["Паттерн", "Где", "Зачем"],
        PATTERN_ROWS,
        [4.5, 6.8, 5.7],
        font_size=10.5,
    )


def add_common_solid(builder: ReportBuilder, focus_title: str, paragraphs: list[str]) -> None:
    builder.h1("3. Разбор архитектуры по SOLID")
    builder.p(
        "Код после пятого спринта сверен с openapi.yaml и тестами. В таблице 3 видно, "
        "как обстоят дела с пятью принципами; дальше разобран тот, который затрагивает "
        "выбранный вариант."
    )
    builder.table(
        "Соответствие архитектуры принципам SOLID",
        ["Принцип", "Состояние", "Что видно в коде"],
        SOLID_ROWS,
        [2.4, 4.2, 10.4],
        font_size=10.5,
    )
    builder.h2(focus_title)
    for text in paragraphs:
        builder.p(text)


def add_common_goal(builder: ReportBuilder, number: int, title: str, student: str,
                    pattern: str) -> None:
    builder.h1("1. Цель работы")
    builder.p(
        f"Нужно собрать схему архитектуры Recepie-book, разобрать её по SOLID и "
        f"переписать один участок кода под вариант {number} («{pattern}»). Вариант "
        f"выполняет {student}. Контракт API и схема БД при этом не меняются."
    )
    builder.p("Для этого нужно:")
    builder.numbered(
        [
            "разложить приложение на компоненты и показать связи между ними;",
            "записать, какие паттерны уже есть и где архитектура мешает расширению;",
            "проверить пять принципов SOLID на текущем коде;",
            f"добавить паттерн «{pattern}» на выбранном участке;",
            "прогнать тесты и оценить, сколько времени экономит изменение.",
        ]
    )


def add_conclusions(builder: ReportBuilder, items: list[str]) -> None:
    builder.h1("5. Выводы")
    builder.numbered(items)


# ---------------------------------------------------------------------------
# Variants 1, 4, 5, 6, 7, 8
# ---------------------------------------------------------------------------

VARIANTS = [
    {
        "number": 1,
        "file_student": "Волков_М_А",
        "student": "Волков Михаил",
        "pattern": "фабрика импортёра",
        "title": "Фабрика импортёра",
        "focus_title": "3.1. OCP и SRP: один режим – один класс",
        "focus": [
            "`main()` в `app/importer/cli.py` делал слишком много: разбирал аргументы, "
            "выбирал режим, открывал пул и запускал импорт. Добавить пятый режим можно "
            "было только правкой этой же функции, причём в нескольких местах.",
            "Теперь у каждого режима свой класс с методом `run()`, `JobFactory` "
            "выбирает класс по аргументам, а `main` только запускает job. Пятый режим "
            "добавляется новым классом и одной строкой в фабрике; остальные режимы при "
            "этом не трогают.",
        ],
        "before_text": (
            "`main()` занимал около 80 строк и держал четыре режима подряд. Проверка "
            "`DATABASE_URL`, создание `Database` и сброс пула повторялись в каждом; "
            "тест режима мог идти только через весь CLI."
        ),
        "before_caption": "Листинг 1 – Фрагмент main() до модернизации (cli.py)",
        "before_code": '''
if args.url:
    return _parse_urls(args)

if args.normalize_quantities:
    if not settings.database_url:
        logger.error("DATABASE_URL is not configured")
        return EXIT_CONFIGURATION
    database = Database(settings.database_url, pool_min=1, pool_max=2)
    updated = backfill_quantities(database)
    return EXIT_OK

if args.enrich:
    if not settings.database_url:
        logger.error("DATABASE_URL is not configured")
        return EXIT_CONFIGURATION
    database = Database(settings.database_url, pool_min=1, pool_max=2)
    stats = enrich_recipes(database, EnrichOptions(...))
    return EXIT_OK
''',
        "after_text": (
            "Режимы стали классами `ImporterJob` с методом `run()`: `UrlParseJob`, "
            "`NormalizeQuantitiesJob`, `EnrichJob`, `DatasetImportJob`. Общая настройка "
            "пула ушла в `_open_database`, коды возврата – в `constants.py`, выбор "
            "режима – в `JobFactory`."
        ),
        "after_caption": "Листинг 2 – Фабрика и новый main() (jobs.py, cli.py)",
        "after_code": '''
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
''',
        "files_text": (
            "Изменены `app/importer/cli.py`, добавлены `app/importer/jobs.py` и "
            "`app/importer/constants.py`. Старые тесты CLI не менялись: поведение "
            "`python -m app.importer` на тех же аргументах прежнее."
        ),
        "limits_text": (
            "Общий пул между режимами не нужен: каждый job открывает своё соединение "
            "на время запуска и закрывает его в `finally`."
        ),
        "tests_text": (
            "Новый `tests/test_importer_jobs.py` содержит 12 проверок: параметризованный "
            "выбор job, приоритет `--url`, отсутствие `DATABASE_URL` для трёх режимов, "
            "разбор URL и ошибку страницы, независимость фабрик с разными настройками."
        ),
        "effect": [
            ["Длина main()", "около 80 строк", "5 строк"],
            ["Ветвлений режимов в одном теле", "4", "0"],
            ["Классов-режимов", "0", "4"],
            ["Тестов на режимы", "0", "12"],
        ],
        "conclusions": [
            "Схема делит приложение на клиент, HTTP-слой, сервисы, доступ к данным и "
            "необязательные подсистемы. Границы совпадают с маршрутами openapi.yaml.",
            "`main()` нарушал SRP и OCP: четыре режима, повторная настройка БД и новая "
            "ветка в середине функции.",
            "`JobFactory` и четыре job-класса убрали ветвления из `main`; старые тесты "
            "CLI и 12 новых проверок подтверждают прежнее поведение.",
            "Пятый режим теперь стоит одного класса и строки в фабрике вместо правки "
            "четырёх веток.",
        ],
    },
    {
        "number": 4,
        "file_student": "Тропина_Елизавета",
        "student": "Тропина Елизавета",
        "pattern": "стратегия ранжирования",
        "title": "Стратегия ранжирования",
        "focus_title": "3.1. OCP: алгоритм ранжирования как объект",
        "focus": [
            "Сервис рекомендаций сам решал, чем считать оценки: проверял флаг "
            "эмбеддингов, доступность модели и откатывался на keyword при ошибке. "
            "Новый алгоритм пришлось бы вписывать в ту же функцию.",
            "Теперь каждый алгоритм – класс с методом `score`. Сервис знает только "
            "протокол `RankingStrategy`, а бонус за лайк оборачивает любую стратегию "
            "отдельным декоратором.",
        ],
        "before_text": (
            "Алгоритм выбирался внутри сервиса, а бонус за лайк прибавлялся отдельным "
            "проходом по списку. Проверить алгоритм без базы и Flask было нельзя."
        ),
        "before_caption": "Листинг 1 – Выбор алгоритма до модернизации (recommendation_service.py)",
        "before_code": '''
def _score_candidates(candidates, product_names, preferences, settings):
    if settings.embeddings_enabled and embeddings.is_available():
        try:
            return _semantic_scores(
                candidates, product_names, preferences, settings
            )
        except EMBEDDING_ERRORS:
            logger.warning(
                "Embedding scoring failed, "
                "falling back to keyword scoring"
            )
    return [
        _keyword_score(row, product_names, preferences)
        for row in candidates
    ]


scores = _score_candidates(
    candidates, product_names, preferences, settings
)
scores = [
    score + (RATING_BONUS if int(row["id"]) in liked_ids else 0.0)
    for row, score in zip(candidates, scores)
]
''',
        "after_text": (
            "В `app/services/ranking.py` лежат `KeywordRanking`, `SemanticRanking`, "
            "`FallbackRanking` и `RatingBonusRanking`. `strategy_for(settings, liked_ids)` "
            "собирает цепочку в прежнем порядке, а сервис делает один вызов `score`."
        ),
        "after_caption": "Листинг 2 – Стратегии и вызов из сервиса (ranking.py)",
        "after_code": '''
class RankingStrategy(Protocol):
    def score(
        self, candidates, product_names, preferences
    ) -> list[float]: ...


def strategy_for(settings, liked_ids=None) -> RankingStrategy:
    keyword = KeywordRanking()
    base = keyword
    if settings.embeddings_enabled and embeddings.is_available():
        base = FallbackRanking(SemanticRanking(settings), keyword)
    return RatingBonusRanking(base, set(liked_ids or ()))


# recommendation_service.py
strategy = ranking.strategy_for(settings, liked_ids)
scores = strategy.score(candidates, product_names, preferences)
''',
        "files_text": (
            "Изменён `app/services/recommendation_service.py`, добавлен "
            "`app/services/ranking.py`. Порядок и результаты сохранены: keyword при "
            "выключенных эмбеддингах, SBERT с откатом при сбое, лайк +0.3, дизлайки "
            "отфильтровываются до ранжирования."
        ),
        "limits_text": (
            "Бонус за лайк остался константой 0.3. Если понадобится настройка, её "
            "придётся добавлять в `Settings` и передавать в `strategy_for`."
        ),
        "tests_text": (
            "`tests/test_recommendation_ranking.py` содержит 10 проверок: доля продуктов "
            "и бонус предпочтения, пустой холодильник, бонус за лайк, откат при ошибке "
            "модели, выбор стратегии по настройке, равенство числа оценок числу "
            "кандидатов."
        ),
        "effect": [
            ["Ветвлений выбора алгоритма в сервисе", "3", "0"],
            ["Классов алгоритмов", "0", "4 и протокол"],
            ["Тестов на ранжирование", "0", "10"],
            ["Точек правки при новом алгоритме", "_score_candidates", "новый класс и strategy_for"],
        ],
        "conclusions": [
            "Рекомендации на схеме стоят отдельным слоем и связаны с моделями, "
            "аллергенами и ML-подсистемой.",
            "Выбор алгоритма был зашит в `_score_candidates`, поэтому новый способ "
            "ранжирования требовал правки сервиса.",
            "`KeywordRanking`, `SemanticRanking`, `FallbackRanking` и "
            "`RatingBonusRanking` заменили ветвления; сервис вызывает `score`.",
            "Порядок бэкендов, бонус за лайк и откат при ошибке модели остались "
            "прежними; 10 новых тестов проверяют стратегии.",
        ],
    },
    {
        "number": 5,
        "file_student": "Савчук_Иван",
        "student": "Савчук Иван",
        "pattern": "подстановка бэкендов векторизации (LSP)",
        "title": "LSP для векторизаторов",
        "focus_title": "3.1. LSP: бэкенд векторизатора как взаимозаменяемый объект",
        "focus": [
            "`encode_texts` возвращала векторы и имя бэкенда. Вектор мог быть словарём "
            "или списком, и `engine` приходилось учитывать это при замене бэкенда.",
            "Интерфейс `TextEncoder` задаёт общий контракт: один вектор на текст, "
            "пустой `centroid` равен `{}`, `similarity` симметрична. "
            "`SparseBowEncoder`, `TfidfEncoder` и `SbertEncoder` подставляются в "
            "`engine` и `knn` без правок клиента.",
        ],
        "before_text": (
            "`encode_texts` сама обрабатывала ошибку SBERT и возвращала имя бэкенда "
            "строкой. `centroid` и `similarity` проверяли `isinstance`, а смешивание "
            "бэкендов всплывало только внутри пайплайна."
        ),
        "before_caption": "Листинг 1 – Векторизация до модернизации (vectorizer.py)",
        "before_code": '''
def encode_texts(texts, settings, model=None) -> tuple[list[Vector], str]:
    if settings.embeddings_enabled and embeddings.is_available():
        try:
            dense = embeddings.encode(list(texts), settings.embedding_model)
        except EMBEDDING_ERRORS:
            logger.warning("SBERT vectorization failed")
        else:
            return [list(vector) for vector in dense], SBERT_BACKEND
    if model is not None:
        return [model.vector(text) for text in texts], TFIDF_BACKEND
    return [sparse_vector(text) for text in texts], SPARSE_BACKEND
''',
        "after_text": (
            "В `vectorizer.py` добавлены `SparseBowEncoder`, `TfidfEncoder`, "
            "`SbertEncoder` и `FallbackEncoder`; `encoder_for` выбирает бэкенд. "
            "`engine` получает энкодер и вызывает `encode`, `centroid`, `similarity`, "
            "а `knn` принимает метрику энкодера."
        ),
        "after_caption": "Листинг 2 – Интерфейс энкодера и использование в engine (vectorizer.py, engine.py)",
        "after_code": '''
class TextEncoder(ABC):
    name: str

    @abstractmethod
    def encode(self, texts: Sequence[str]) -> list[Vector]: ...

    def centroid(self, vectors: Sequence[Vector]) -> Vector:
        return centroid(vectors)

    def similarity(self, left: Vector, right: Vector) -> float:
        return similarity(left, right)


# engine.py
vector_encoder = encoder or vectorizer.encoder_for(settings, model)
vectors = vector_encoder.encode(texts)
profile = vector_encoder.centroid(vectors[: len(sample_texts)])
nearest = knn.k_nearest(profile, recipe_vectors, k=neighbours,
                        metric=vector_encoder.similarity)
''',
        "files_text": (
            "Изменены `app/ml/vectorizer.py`, `app/ml/engine.py`, `app/ml/knn.py`. "
            "Порядок бэкендов прежний: SBERT, затем TF-IDF, затем bag-of-lemmas; "
            "статистика `vectorizer` в ответе сохранилась."
        ),
        "limits_text": (
            "`FallbackEncoder` меняет `name` после ошибки, поэтому статистика "
            "показывает фактический бэкенд. Смешивать векторы разных бэкендов "
            "по-прежнему нельзя: `similarity` вернёт ошибку."
        ),
        "tests_text": (
            "`tests/test_ml_encoder.py` содержит 10 проверок: контракт трёх бэкендов, "
            "выбор через `encoder_for`, откат SBERT, подстановка произвольного энкодера "
            "в engine, запрет смешивания векторов и метрика KNN."
        ),
        "effect": [
            ["Проверок isinstance при векторизации", "2", "0"],
            ["Классов бэкендов", "0", "4 и интерфейс"],
            ["Контрактных тестов", "0", "10"],
            ["Точек правки при новом бэкенде", "3 функции", "новый класс и encoder_for"],
        ],
        "conclusions": [
            "ML-подсистема на схеме отделена от API и сервисов и включает "
            "предобработку, векторизацию, KNN и аллергены.",
            "`encode_texts` возвращала разные типы векторов, поэтому `engine` зависел "
            "от имени бэкенда, а не только от интерфейса.",
            "`TextEncoder` и четыре реализации сделали бэкенды взаимозаменяемыми; "
            "`engine` и `knn` работают через интерфейс.",
            "Порядок SBERT → TF-IDF → bag-of-lemmas сохранён, ответ API не изменился, "
            "контракт проверяют 10 тестов.",
        ],
    },
    {
        "number": 6,
        "file_student": "Журавлев_Владислав",
        "student": "Журавлев Владислав",
        "pattern": "инверсия зависимостей в корзине (DIP)",
        "title": "DIP для корзины",
        "focus_title": "3.1. DIP и ISP: сервис зависит от порта, а не от MCP",
        "focus": [
            "`cart_service` создавал `VkusvillClient` сам и ловил его `VkusvillError`. "
            "Логика корзины оказывалась связана с транспортом MCP: заменить провайдера "
            "товаров, не трогая сервис, было нельзя.",
            "Порт `ProductCatalog` описывает два метода, которые нужны корзине, так что "
            "заодно сужается интерфейс. Конкретный адаптер выбирается в `api/cart.py`, "
            "в точке сборки.",
        ],
        "before_text": (
            "Сервис импортировал конкретный клиент, создавал его из настроек и знал "
            "единственный тип ошибки. Второй провайдер товаров потребовал бы правки "
            "сервиса."
        ),
        "before_caption": "Листинг 1 – Зависимость от клиента до модернизации (cart_service.py)",
        "before_code": '''
from ..integrations.vkusvill import VkusvillClient, VkusvillError


def build_cart(db, user_id, payload, settings, *, client=None):
    ...
    mcp = client or VkusvillClient(
        settings.vkusvill_mcp_url, timeout=settings.vkusvill_mcp_timeout
    )
    ...
    except VkusvillError as exc:
        raise BadGateway("Vkusvill MCP did not answer the search") from exc
''',
        "after_text": (
            "В `app/ports.py` описаны `ProductCatalog` и `CatalogError`; "
            "`VkusvillError` стал наследником `CatalogError`. Сервис принимает "
            "`catalog: ProductCatalog`, а `api/cart.py` создаёт `VkusvillClient` и "
            "передаёт его в сервис."
        ),
        "after_caption": "Листинг 2 – Порт и точка сборки (ports.py, api/cart.py)",
        "after_code": '''
class ProductCatalog(Protocol):
    def search(self, query: str, limit: int = 3) -> list[dict]: ...
    def cart_link(self, products: Sequence[dict]) -> str: ...


# app/api/cart.py, точка сборки
catalog = VkusvillClient(settings.vkusvill_mcp_url,
                         timeout=settings.vkusvill_mcp_timeout)
answer = cart_service.build_cart(
    get_db(), current_user_id(), payload, settings, catalog=catalog
)
''',
        "files_text": (
            "Добавлен `app/ports.py`, изменены `app/services/cart_service.py`, "
            "`app/api/cart.py` и `app/integrations/vkusvill.py`. Тесты корзины "
            "подменяют адаптер в точке сборки, а новый тест передаёт в сервис "
            "независимый `InMemoryCatalog`."
        ),
        "limits_text": (
            "OAuth-функции ВкусВилла не подключены: порт закрывает поиск и ссылку на "
            "корзину, но не персональные скидки и наличие по адресу."
        ),
        "tests_text": (
            "`tests/test_cart_ports.py` проверяет структурное соответствие "
            "`VkusvillClient` протоколу, наследование ошибки, полный сценарий корзины "
            "с другим адаптером. Сценарии 401, 404, 400, 502, 503 и количества "
            "упаковок остались без изменений."
        ),
        "effect": [
            ["Импортов конкретного клиента в сервисе", "1", "0"],
            ["Типов ошибок, которые ловит сервис", "VkusvillError", "CatalogError"],
            ["Мест выбора провайдера", "сервис", "api/cart.py"],
            ["Адаптеров в тестах", "monkeypatch класса", "фейк, переданный в порт"],
        ],
        "conclusions": [
            "На схеме интеграция с ВкусВиллом стоит отдельным блоком рядом с сервисом "
            "корзины.",
            "`cart_service` импортировал `VkusvillClient` и ловил `VkusvillError`, то "
            "есть зависел от MCP.",
            "Порт `ProductCatalog` и точка сборки в `api/cart.py` развели логику и "
            "транспорт; ошибки сведены к `CatalogError`.",
            "`POST /cart_link` отвечает как раньше; тесты покрывают второй адаптер и "
            "прежние коды 400, 401, 404, 502 и 503.",
        ],
    },
    {
        "number": 7,
        "file_student": "Потапов_Артем",
        "student": "Потапов Артем",
        "pattern": "фасад профиля предпочтений",
        "title": "Фасад профиля",
        "focus_title": "3.1. SRP и ISP: профиль за одним методом",
        "focus": [
            "Профиль собирался в `rating_service.preferences`: сервис читал "
            "пользователя, оценки и аллергии, хотя его задача – поставить или снять "
            "оценку. Endpoint при этом знал, из каких источников берётся ответ.",
            "`ProfileFacade` прячет эту подсистему за одним методом. API больше не "
            "знает ни про модели, ни про сериализацию, ни про запасной вариант с "
            "текстовой колонкой аллергий.",
        ],
        "before_text": (
            "Сборка профиля жила в сервисе оценок и повторяла правило "
            "«нормализованная таблица важнее текстовой колонки». Новое поле профиля "
            "требовало правки сервиса и endpoint."
        ),
        "before_caption": "Листинг 1 – Сборка профиля до модернизации (rating_service.py)",
        "before_code": '''
def preferences(db, user_id):
    user = users_model.get_user_by_id(db, user_id)
    if user is None:
        raise Unauthorized("User from the token does not exist")
    rows = ratings_model.list_rated_recipes(db, user_id)
    totals = ratings_model.counts(db, user_id)
    allergies = users_model.list_user_allergies(db, user_id) or parse_terms(
        user["allergies"]
    )
    return {"liked": totals["like"], "disliked": totals["dislike"],
            "allergies": allergies, "ratings": [...]}
''',
        "after_text": (
            "Сборка перенесена в `ProfileFacade.preferences`; сервис оценок занимается "
            "только оценками. Endpoint вызывает `profile_facade.preferences` и "
            "возвращает готовое тело ответа."
        ),
        "after_caption": "Листинг 2 – Фасад и endpoint (profile_facade.py, ratings.py)",
        "after_code": '''
class ProfileFacade:
    def __init__(self, db: Database) -> None:
        self._db = db

    def preferences(self, user_id: int) -> dict:
        user = users_model.get_user_by_id(self._db, user_id)
        if user is None:
            raise Unauthorized("User from the token does not exist")
        ...
        return {"liked": ..., "disliked": ...,
                "allergies": ..., "ratings": [...]}


# app/api/ratings.py
return jsonify(profile_facade.preferences(get_db(), current_user_id())), 200
''',
        "files_text": (
            "Добавлен `app/services/profile_facade.py`; из "
            "`app/services/rating_service.py` удалён `preferences` и лишние импорты; "
            "`app/api/ratings.py` вызывает фасад. Форма ответа не изменилась."
        ),
        "limits_text": (
            "Фасад не кэширует профиль: каждый запрос по-прежнему читает пользователя, "
            "оценки и аллергии из базы."
        ),
        "tests_text": (
            "`tests/test_profile_facade.py` содержит 4 проверки: сборка оценок и "
            "аллергий, откат к текстовой колонке, приоритет нормализованных аллергий, "
            "несуществующий пользователь. `tests/test_ratings.py` не менялся."
        ),
        "effect": [
            ["Модулей, которые знает endpoint профиля", "3", "1 фасад"],
            ["Причин изменения rating_service", "2", "1"],
            ["Мест с правилом отката аллергий", "2", "1"],
            ["Тестов на профиль", "0", "4"],
        ],
        "conclusions": [
            "Профиль на схеме связан с моделями пользователей и оценок, но endpoint "
            "не должен знать об этом напрямую.",
            "`rating_service.preferences` смешивал оценки с профилем и повторял "
            "правило отката аллергий.",
            "`ProfileFacade` собрал профиль в одном методе; `rating_service` "
            "занимается только оценками.",
            "Ответ `GET /profile/preferences` не изменился; 4 новых теста проверяют "
            "приоритет нормализованных аллергий и ошибку пользователя.",
        ],
    },
    {
        "number": 8,
        "file_student": "Мокрецов_Егор",
        "student": "Мокрецов Егор",
        "pattern": "цепочка обязанностей в валидации",
        "title": "Цепочка обязанностей",
        "focus_title": "3.1. SRP и OCP: одно правило – одно звено",
        "focus": [
            "`recipe_service._validated` проверял пять полей одним словарным литералом. "
            "Порядок проверок был важен, но держался на порядке ключей; новое правило "
            "снова вело в середину функции.",
            "В цепочке каждое звено проверяет своё поле и передаёт запрос дальше либо "
            "останавливает его ошибкой. Порядок проверок и тексты ошибок остались "
            "прежними.",
        ],
        "before_text": (
            "Четыре одинаковых вызова `require_string` и один `optional_int_in_range` "
            "стояли в одном литерале. Новая проверка заставляла перечитывать весь блок."
        ),
        "before_caption": "Листинг 1 – Валидация до модернизации (recipe_service.py)",
        "before_code": '''
def _validated(payload: dict) -> dict:
    return {
        "name": require_string(
            payload, "name", max_length=MAX_RECIPE_NAME_LENGTH
        ),
        "ingredients": require_string(payload, "ingredients",
                                     max_length=MAX_TEXT_FIELD_LENGTH),
        "instructions": require_string(payload, "instructions",
                                       max_length=MAX_INSTRUCTION_LENGTH),
        "difficulty_level": require_string(
            payload, "difficulty_level",
            max_length=MAX_DIFFICULTY_LENGTH),
        "cooking_time_minutes": optional_int_in_range(
            payload, "cooking_time_minutes",
            minimum=MIN_COOKING_TIME_MINUTES,
            maximum=MAX_COOKING_TIME_MINUTES),
    }
''',
        "after_text": (
            "В `recipe_validation.py` добавлены `ValidationHandler`, "
            "`RequiredTextHandler`, `OptionalIntRangeHandler` и `ValidationChain`. "
            "`build_recipe_input_chain` собирает звенья в прежнем порядке, "
            "`validate_recipe_payload` запускает первое."
        ),
        "after_caption": "Листинг 2 – Цепочка и вызов из сервиса (recipe_validation.py)",
        "after_code": '''
def build_recipe_input_chain() -> ValidationChain:
    return ValidationChain([
        RequiredTextHandler("name", MAX_RECIPE_NAME_LENGTH),
        RequiredTextHandler("ingredients", MAX_TEXT_FIELD_LENGTH),
        RequiredTextHandler("instructions", MAX_INSTRUCTION_LENGTH),
        RequiredTextHandler("difficulty_level", MAX_DIFFICULTY_LENGTH),
        OptionalIntRangeHandler("cooking_time_minutes",
                                MIN_COOKING_TIME_MINUTES,
                                MAX_COOKING_TIME_MINUTES),
    ])


# recipe_service.py
recipe_id = recipes_model.create_recipe(
    db, validate_recipe_payload(payload)
)
''',
        "files_text": (
            "Добавлен `app/services/recipe_validation.py`; из "
            "`app/services/recipe_service.py` удалён `_validated`, оба метода CRUD "
            "вызывают `validate_recipe_payload`. Тесты API рецептов не менялись."
        ),
        "limits_text": (
            "Цепочка проверяет только схему `RecipeInput`. Пользовательские рецепты "
            "из `user_recipe_service` валидируются отдельно, их цепочка не затрагивает."
        ),
        "tests_text": (
            "`tests/test_recipe_validation.py` содержит 12 проверок: нормализация, "
            "необязательное время, каждое обязательное поле, порядок ошибок, длина "
            "названия, диапазон и тип времени, расширение цепочки, пустая цепочка."
        ),
        "effect": [
            ["Однотипных вызовов в одной функции", "4", "0"],
            ["Классов-правил", "0", "2 и базовый"],
            ["Мест правки при новом правиле", "литерал _validated", "новый класс и звено"],
            ["Тестов на валидацию рецепта", "0", "12"],
        ],
        "conclusions": [
            "Валидация рецепта относится к слою сервисов и не зависит от Flask.",
            "`_validated` держал пять правил в одном литерале, а порядок проверок был "
            "неявным.",
            "Цепочка из `RequiredTextHandler` и `OptionalIntRangeHandler` сохранила "
            "порядок и тексты ошибок.",
            "`POST` и `PUT /recipes` отвечают как раньше; 12 тестов проверяют поля, "
            "границы и расширение цепочки.",
        ],
    },
]


# ---------------------------------------------------------------------------
# Individual reports
# ---------------------------------------------------------------------------

def build_individual(variant: dict) -> Path:
    number = variant["number"]
    builder = ReportBuilder()
    add_common_goal(
        builder, number, variant["title"], variant["student"], variant["pattern"]
    )
    add_common_architecture(builder)
    add_common_solid(builder, variant["focus_title"], variant["focus"])

    builder.h1(f"4. Модернизация по варианту {number}")
    builder.h2("4.1. Исходное состояние")
    builder.p(variant["before_text"])
    builder.code(variant["before_caption"], variant["before_code"])

    builder.h2("4.2. Что изменено")
    builder.p(variant["after_text"])
    builder.code(variant["after_caption"], variant["after_code"])
    builder.p(variant["files_text"])
    builder.p(variant["limits_text"])

    builder.h2("4.3. Проверка")
    builder.p(variant["tests_text"])
    builder.table(
        "Результат модернизации",
        ["Показатель", "До", "После"],
        variant["effect"],
        [8.0, 4.5, 4.5],
    )
    add_conclusions(builder, variant["conclusions"])

    filename = (
        f"Практическое_занятие_6_вариант_{number}_{variant['file_student']}_{GROUP}.docx"
    )
    path = BASE / filename
    builder.save(path)
    return path


# ---------------------------------------------------------------------------
# Combined report for variants 2, 3 and 9
# ---------------------------------------------------------------------------

def add_extra_goal(builder: ReportBuilder) -> None:
    builder.h1("1. Цель работы")
    builder.p(
        "Нужно собрать схему архитектуры Recepie-book, разобрать её по SOLID и "
        "закрыть варианты 2, 3 и 9, которые остались без персональных владельцев. В "
        "команде шесть человек, поэтому эти три паттерна сделаны одной веткой. "
        "Контракт API и схема БД не менялись."
    )
    builder.p("Для этого нужно:")
    builder.numbered(
        [
            "разложить приложение на компоненты и показать связи между ними;",
            "записать, какие паттерны уже есть и где архитектура мешает расширению;",
            "проверить пять принципов SOLID на текущем коде;",
            "добавить локатор сервисов, наблюдателя и строителя;",
            "прогнать тесты и посмотреть, что даёт каждый паттерн.",
        ]
    )


def add_extra_architecture(builder: ReportBuilder) -> None:
    add_common_architecture(builder)


def add_extra_solid(builder: ReportBuilder) -> None:
    builder.h1("3. Разбор архитектуры по SOLID")
    builder.p(
        "Код после пятого спринта сверен с openapi.yaml и тестами. Таблица 3 "
        "фиксирует состояние пяти принципов; дополнительные варианты затрагивают DIP, "
        "OCP и SRP."
    )
    builder.table(
        "Соответствие архитектуры принципам SOLID",
        ["Принцип", "Состояние", "Что видно в коде"],
        SOLID_ROWS,
        [2.4, 4.2, 10.4],
        font_size=10.5,
    )
    builder.h2("3.1. Принципы, которые усиливают дополнительные варианты")
    builder.p(
        "Локатор сервисов снимает зависимость от внутреннего словаря приложения "
        "(DIP). Наблюдатель даёт точку расширения без правки сервиса (OCP). Строитель "
        "отделяет сборку ответа от оркестрации корзины (SRP)."
    )


def add_variant_locator(builder: ReportBuilder) -> None:
    builder.h1("4. Вариант 2. Локатор сервисов")
    builder.h2("4.1. Исходное состояние")
    builder.p(
        "`create_app` складывал зависимости в `app.extensions[\"db\"]` и "
        "`app.extensions[\"rate_limiter\"]`, а потребители читали эти ключи напрямую. "
        "Единой точки поиска сервиса не было, а тестовая подмена требовала знать "
        "внутреннее устройство приложения."
    )
    builder.code(
        "Листинг 1 – Чтение зависимостей до модернизации (context.py, security.py)",
        '''
# app/context.py
def get_db(app=None):
    target = app or current_app
    return target.extensions["db"]

# app/security.py
limiter = current_app.extensions.get("rate_limiter")
''',
    )
    builder.h2("4.2. Что изменено")
    builder.p(
        "`ServiceLocator` даёт методы `register`, `register_factory`, `get`, "
        "`override` и `names`. Локатор создаётся в `create_app` и лежит в "
        "`app.extensions[\"services\"]`; `context.get_service` теперь единственный "
        "способ получить сервис. `get_db` и `get_settings` – тонкие обёртки."
    )
    builder.code(
        "Листинг 2 – Регистрация сервисов и доступ по имени (app/__init__.py, context.py)",
        '''
services = ServiceLocator()
services.register("settings", app.config["SETTINGS"])
services.register("db", Database(...))
services.register("events", build_event_bus())
services.register("rate_limiter", InMemoryRateLimiter(...))
app.extensions["services"] = services


def get_service(name: str, app: Flask | None = None):
    target = app or current_app
    return target.extensions["services"].get(name)
''',
    )
    builder.p(
        "Локатор живёт в процессе приложения. Несколько процессов не делят один "
        "реестр, для них понадобился бы внешний реестр сервисов."
    )
    builder.h2("4.3. Проверка")
    builder.p(
        "`tests/test_service_locator.py` содержит 7 проверок: регистрация, запрет "
        "дубля, ленивая фабрика с одним вызовом, неизвестный сервис, подмена, доступ "
        "через `get_service`, подмена базы в тесте. Существующие тесты используют "
        "`get_db` и не зависят от устройства `app.extensions`."
    )


def add_variant_observer(builder: ReportBuilder) -> None:
    builder.h1("5. Вариант 3. Наблюдатель")
    builder.h2("5.1. Исходное состояние")
    builder.p(
        "Сервис оценок был единственным местом, которое знало, что оценка поставлена. "
        "Чтобы добавить аналитику, уведомление или аудит, пришлось бы править "
        "`rate_recipe`, то есть нарушать OCP."
    )
    builder.code(
        "Листинг 1 – Оценка без события (rating_service.py)",
        '''
row = ratings_model.upsert_rating(db, user_id, recipe_id, value)
return {
    "message": f"Recipe {recipe_id} rated as {value}",
    "recipe_id": recipe_id,
    "value": value,
    "created_at": iso_datetime(row["created_at"]),
}
''',
    )
    builder.h2("5.2. Что изменено")
    builder.p(
        "Добавлен `EventBus`: субъект наблюдателя с `subscribe`, `publish` и "
        "`subscribers`. Ошибка одного наблюдателя логируется и не ломает запрос. Шина "
        "регистрируется в локаторе как сервис `events`, наблюдатель по умолчанию "
        "пишет событие в лог. Сервис оценок публикует `recipe.rated` и "
        "`recipe.rating_removed`."
    )
    builder.code(
        "Листинг 2 – Публикация события и шина (events.py, rating_service.py)",
        '''
publish("recipe.rated", user_id=user_id, recipe_id=recipe_id, value=value)


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = {}

    def subscribe(self, event: str, handler: EventHandler) -> None:
        self._handlers.setdefault(event, []).append(handler)

    def publish(self, event: str, payload: dict) -> None:
        for handler in tuple(self._handlers.get(event, ())):
            try:
                handler(event, payload)
            except Exception:
                logger.warning(
                    "Observer for event %s failed",
                    event,
                    exc_info=True,
                )
''',
    )
    builder.p(
        "События и подписчики хранятся в памяти процесса: после перезапуска они "
        "исчезают, а доставка не гарантируется."
    )
    builder.h2("5.3. Проверка")
    builder.p(
        "`tests/test_events.py` содержит 7 проверок: доставка двум наблюдателям по "
        "порядку, изоляция падающего наблюдателя, пустая подписка, события рейтинга и "
        "снятия рейтинга через API, отсутствие влияния наблюдателя на код ответа."
    )


def add_variant_builder(builder: ReportBuilder) -> None:
    builder.h1("6. Вариант 9. Строитель")
    builder.h2("6.1. Исходное состояние")
    builder.p(
        "`cart_service.build_cart` вёл три параллельных списка (`matched`, "
        "`unmatched`, `products`) и собирал ответ в нескольких `return`. Добавление "
        "поля в ответ требовало правки каждого возврата."
    )
    builder.code(
        "Листинг 1 – Сборка ответа корзины до модернизации (cart_service.py)",
        '''
matched: list[dict] = []
unmatched: list[str] = []
products: list[dict] = []
...
products.append({"id": product["id"], "q": quantity})
matched.append({"ingredient": ..., "product_id": ..., "quantity": quantity})
...
if not products:
    return {"message": "Vkusvill has no products...", "link": None,
            "matched": [], "unmatched": unmatched}
...
return {"message": f"Cart with {len(matched)} product(s) is ready",
        "link": link, "matched": matched, "unmatched": unmatched}
''',
    )
    builder.h2("6.2. Что изменено")
    builder.p(
        "`CartBuilder` собирает ответ по шагам: `add` добавляет строку и товар, "
        "`skip` запоминает ингредиент без товара, `set_link` сохраняет ссылку, "
        "`build` отдаёт тело ответа. Списки товаров и совпадений отдаются копиями, "
        "поэтому вызывающий код не может изменить состояние builder."
    )
    builder.code(
        "Листинг 2 – Использование строителя (cart_service.py)",
        '''
builder = CartBuilder()
...
builder.add(
    ingredient=str(item["name"]), product_id=int(product["id"]),
    product_name=_clean_text(product.get("name")),
    quantity=quantity, price=_price(product), url=product.get("url"))
...
builder.skip(str(item["name"]))
...
if not builder.products:
    return builder.build()
builder.set_link(catalog.cart_link(builder.products))
return builder.build()
''',
    )
    builder.p(
        "Строитель собирает только ответ. Поиск товаров, количество упаковок и вызовы "
        "каталога остались в `cart_service`."
    )
    builder.h2("6.3. Проверка")
    builder.p(
        "`tests/test_cart_builder.py` содержит 4 проверки: полная сборка с двумя "
        "товарами и одним пропуском, вариант без товаров, защита внутреннего списка "
        "от изменения, установка ссылки после товаров. `tests/test_cart_link.py` и "
        "`tests/test_cart_ports.py` подтверждают прежнее поведение endpoint."
    )


def build_extra() -> Path:
    builder = ReportBuilder()
    add_extra_goal(builder)
    add_extra_architecture(builder)
    add_extra_solid(builder)
    add_variant_locator(builder)
    add_variant_observer(builder)
    add_variant_builder(builder)

    builder.h1("7. Выводы")
    builder.table(
        "Итог по дополнительным вариантам",
        ["Вариант", "Паттерн", "Что добавлено", "Тестов"],
        [
            ["2", "Локатор сервисов", "ServiceLocator и get_service", "7"],
            ["3", "Наблюдатель", "EventBus и события оценок", "7"],
            ["9", "Строитель", "CartBuilder для ответа корзины", "4"],
        ],
        [2.4, 4.2, 8.4, 2.0],
        font_size=11,
    )
    builder.numbered(
        [
            "Схема и разбор SOLID общие для всех отчётов; варианты 2, 3 и 9 опираются "
            "на те же границы слоёв.",
            "Локатор заменил чтение `app.extensions` вызовом `get_service`; тесты "
            "подменяют зависимости через `override`.",
            "Наблюдатель отделил реакцию на оценку от `rating_service`; упавший "
            "наблюдатель не меняет ответ API.",
            "Строитель собрал ответ корзины в `CartBuilder`; `POST /cart_link` "
            "отвечает как раньше.",
        ]
    )

    filename = f"Практическое_занятие_6_варианты_2_3_9_{GROUP}.docx"
    path = BASE / filename
    builder.save(path)
    return path


def main() -> None:
    paths = [build_individual(variant) for variant in VARIANTS]
    paths.append(build_extra())
    for path in paths:
        print(path.name)


if __name__ == "__main__":
    main()
