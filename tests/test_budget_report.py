import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from budget_report import build_report, cents, main, render_html, rubles


class ReportTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.expenses = base / "expenses.csv"
        self.limits = base / "limits.csv"
        self.output = base / "report.html"
        self.write_expenses(
            "2026-10-31,Продукты,500.00\n"
            "2026-11-01,Продукты,10.03\n"
            "2026-11-30,Продукты,0.07\n"
            "2026-11-05,Книги,3.55\n"
            "2026-11-07,Транспорт,4.00\n"
            "2026-12-01,Продукты,700.00\n"
        )
        self.write_limits("Продукты,10.00\nТранспорт,4\nСвязь,8.00\n")

    def write_expenses(self, rows):
        self.expenses.write_text("date,category,amount\n" + rows, encoding="utf-8-sig")

    def write_limits(self, rows):
        self.limits.write_text("category,limit\n" + rows, encoding="utf-8")

    def test_month_boundaries_and_budget_statuses(self):
        report = build_report(self.expenses, self.limits, "2026-11")
        self.assertEqual(report.transactions, 4)
        self.assertEqual(report.total, 1765)
        self.assertEqual(
            [(row.name, row.spent, row.balance) for row in report.categories],
            [
                ("Продукты", 1010, -10),
                ("Транспорт", 400, 0),
                ("Книги", 355, None),
                ("Связь", 0, 800),
            ],
        )
        self.assertEqual([row.name for row in report.over_budget], ["Продукты"])

    def test_empty_month_keeps_budget_categories(self):
        report = build_report(self.expenses, self.limits, "2026-09")
        self.assertEqual((report.total, report.transactions, len(report.categories)), (0, 0, 3))

    def test_zero_limit_can_be_exceeded(self):
        self.write_limits("Продукты,0\n")
        report = build_report(self.expenses, self.limits, "2026-11")
        self.assertEqual(report.over_budget[0].balance, -1010)

    def test_invalid_data_contains_line_number_and_reason(self):
        bad_rows = {
            "2026-11-31,Продукты,20": "некорректная дата",
            "2026-11-10,Продукты,12.345": "денежная сумма",
            "2026-11-10,,12.30": "категорию расхода",
            "2026-11-10,Продукты": "ожидалось полей",
        }
        for row, reason in bad_rows.items():
            with self.subTest(row=row):
                self.write_expenses(row + "\n")
                with self.assertRaisesRegex(ValueError, rf"expenses\.csv:2:.*{reason}"):
                    build_report(self.expenses, self.limits, "2026-11")

    def test_duplicate_limit_fails(self):
        self.write_limits("Книги,10\nКниги,20\n")
        with self.assertRaisesRegex(ValueError, r"limits\.csv:3:.*повторная"):
            build_report(self.expenses, self.limits, "2026-11")

    def test_html_escapes_category(self):
        self.write_expenses("2026-11-01,<script>alert(1)</script>,10\n")
        report = build_report(self.expenses, self.limits, "2026-11")
        html = render_html(report)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>", html)

    def test_cli_returns_error_for_invalid_month_without_creating_report(self):
        arguments = [
            "--expenses", str(self.expenses), "--limits", str(self.limits),
            "--month", "2026-13", "--output", str(self.output),
        ]
        with redirect_stderr(StringIO()) as errors:
            self.assertEqual(main(arguments), 2)
        self.assertIn("ГГГГ-ММ", errors.getvalue())
        self.assertFalse(self.output.exists())

    def test_currency_format_and_precision(self):
        self.assertEqual(cents("10.01"), 1001)
        self.assertEqual(cents("10.1"), 1010)
        self.assertEqual(rubles(-120010), "−1 200,10 ₽")
        for value in ("0", "nan", "-10.00", "12,20", "1.011"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cents(value)
