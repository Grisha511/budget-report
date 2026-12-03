"""Generate a monthly budget report from two CSV files."""

import argparse
import csv
import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path


@dataclass(frozen=True)
class Category:
    name: str
    spent: int
    limit: int | None

    @property
    def balance(self) -> int | None:
        return None if self.limit is None else self.limit - self.spent


@dataclass(frozen=True)
class Report:
    month: str
    transactions: int
    categories: tuple[Category, ...]

    @property
    def total(self) -> int:
        return sum(category.spent for category in self.categories)

    @property
    def over_budget(self) -> tuple[Category, ...]:
        return tuple(
            category for category in self.categories
            if category.balance is not None and category.balance < 0
        )


def csv_rows(path: Path, columns: tuple[str, ...]) -> Iterator[tuple[str, list[str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if tuple(next(reader, [])) != columns:
                raise ValueError(f"{path}: ожидается заголовок {','.join(columns)}")
            for row in reader:
                if not row:
                    continue
                location = f"{path}:{reader.line_num}"
                if len(row) != len(columns):
                    raise ValueError(f"{location}: ожидалось полей: {len(columns)}")
                yield location, [field.strip() for field in row]
        except csv.Error as error:
            raise ValueError(f"{path}:{reader.line_num}: {error}") from error


def parse_date(value: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"ожидается дата ГГГГ-ММ-ДД, получено {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"некорректная дата {value!r}") from error


def cents(value: str, *, allow_zero: bool = False) -> int:
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", value):
        raise ValueError(f"некорректная денежная сумма {value!r}")
    whole, _, fraction = value.partition(".")
    amount = 100 * int(whole) + int(fraction.ljust(2, "0"))
    if amount == 0 and not allow_zero:
        raise ValueError("сумма расхода должна быть больше нуля")
    return amount


def build_report(expenses: Path, budget: Path, month: str) -> Report:
    try:
        parse_date(f"{month}-01")
    except ValueError as error:
        raise ValueError(f"укажите месяц в формате ГГГГ-ММ, получено {month!r}") from error
    limits: dict[str, int] = {}
    for location, (name, amount) in csv_rows(budget, ("category", "limit")):
        try:
            if not name or name in limits:
                raise ValueError(f"пустая или повторная категория {name!r}")
            limits[name] = cents(amount, allow_zero=True)
        except ValueError as error:
            raise ValueError(f"{location}: {error}") from error

    totals: Counter[str] = Counter()
    transactions = 0
    for location, (day, name, amount) in csv_rows(expenses, ("date", "category", "amount")):
        try:
            expense_date = parse_date(day)
            if not name:
                raise ValueError("укажите категорию расхода")
            expense = cents(amount)
        except ValueError as error:
            raise ValueError(f"{location}: {error}") from error
        if expense_date.isoformat().startswith(month):
            totals[name] += expense
            transactions += 1

    names = sorted(totals.keys() | limits.keys(), key=lambda name: (-totals[name], name))
    return Report(
        month,
        transactions,
        tuple(Category(name, totals[name], limits.get(name)) for name in names),
    )


def rubles(amount: int) -> str:
    sign = "−" if amount < 0 else ""
    whole, fraction = divmod(abs(amount), 100)
    return f"{sign}{whole:,}".replace(",", " ") + f",{fraction:02d} ₽"


def render_row(category: Category) -> str:
    if category.limit is None:
        limit_cell, balance_cell, status = "—", "—", "Без лимита"
        style = ""
    else:
        balance = category.limit - category.spent
        limit_cell = rubles(category.limit)
        balance_cell = rubles(balance)
        status = "Перерасход" if balance < 0 else "В пределах лимита"
        style = ' class="over"' if balance < 0 else ""
    return (
        f"<tr{style}><th scope=\"row\">{escape(category.name)}</th>"
        f"<td>{rubles(category.spent)}</td><td>{limit_cell}</td>"
        f"<td>{balance_cell}</td><td>{status}</td></tr>"
    )


def render_html(report: Report) -> str:
    rows = "\n".join(render_row(category) for category in report.categories)
    if not rows:
        rows = '<tr><td colspan="5">Нет категорий и расходов.</td></tr>'
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Отчёт о расходах за {report.month}</title>
  <style>
    body {{ margin: 0; background: #f3f5f6; color: #17292c;
      font: 16px/1.5 system-ui, sans-serif; }}
    main {{ max-width: 860px; margin: 0 auto; padding: 2rem 1rem; }}
    h1 {{ line-height: 1.15; }}
    .stats {{ display: flex; flex-wrap: wrap; gap: .75rem; margin-bottom: 1.5rem; }}
    .stats div {{ flex: 1 1 180px; background: #fff; padding: 1rem;
      border: 1px solid #d5dfdf; border-radius: .6rem; }}
    dd {{ margin: .25rem 0 0; font-size: 1.5rem; font-weight: 700; }}
    .table {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; }}
    caption {{ text-align: left; font-size: 1.25rem; font-weight: 700; margin-bottom: .5rem; }}
    th, td {{ text-align: left; padding: .65rem; border-bottom: 1px solid #d5dfdf; }}
    td:nth-child(2), td:nth-child(3), td:nth-child(4) {{ white-space: nowrap; }}
    thead {{ background: #dcece8; }}
    .over {{ background: #fce8e7; color: #7d2420; }}
  </style>
</head>
<body>
<main>
  <h1>Отчёт о расходах за {report.month}</h1>
  <dl class="stats">
    <div><dt>Всего расходов</dt><dd>{rubles(report.total)}</dd></div>
    <div><dt>Операций</dt><dd>{report.transactions}</dd></div>
    <div><dt>Категорий с перерасходом</dt><dd>{len(report.over_budget)}</dd></div>
  </dl>
  <div class="table" tabindex="0" role="region" aria-label="Расходы по категориям">
    <table>
      <caption>Расходы по категориям</caption>
      <thead><tr><th scope="col">Категория</th><th scope="col">Расходы</th>
      <th scope="col">Лимит</th><th scope="col">Остаток</th><th scope="col">Статус</th></tr></thead>
      <tbody>
      {rows}
      </tbody>
    </table>
  </div>
</main>
</body>
</html>
"""


def render_summary(report: Report) -> str:
    return (
        f"## Отчёт о расходах за {report.month}\n\n"
        f"- Операций за месяц — {report.transactions}\n"
        f"- Всего расходов — {rubles(report.total)}\n"
        f"- Категорий с перерасходом — {len(report.over_budget)}\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Собрать месячный отчёт о расходах")
    parser.add_argument("--expenses", type=Path, required=True, help="CSV с расходами")
    parser.add_argument("--limits", type=Path, required=True, help="CSV с лимитами")
    parser.add_argument("--month", required=True, help="Месяц в формате ГГГГ-ММ")
    parser.add_argument("--output", type=Path, required=True, help="Путь к HTML-отчёту")
    parser.add_argument("--summary", type=Path, help="Путь к краткой сводке Markdown")
    args = parser.parse_args(argv)
    try:
        paths = [args.expenses, args.limits, args.output]
        if args.summary is not None:
            paths.append(args.summary)
        if len(set(path.resolve() for path in paths)) != len(paths):
            raise ValueError("входные файлы и отчёты должны иметь разные пути")
        report = build_report(args.expenses, args.limits, args.month)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_html(report), encoding="utf-8")
        if args.summary is not None:
            args.summary.parent.mkdir(parents=True, exist_ok=True)
            args.summary.write_text(render_summary(report), encoding="utf-8")
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    print(f"Готово: {args.output}. Операций: {report.transactions}. Итого: {rubles(report.total)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
