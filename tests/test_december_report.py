import unittest
from pathlib import Path

from budget_report import build_report


class DecemberReportTest(unittest.TestCase):
    def test_december_transport_balance(self):
        data = Path(__file__).resolve().parents[1] / "data"
        report = build_report(data / "expenses.csv", data / "limits.csv", "2026-12")
        transport = next(category for category in report.categories if category.name == "Транспорт")

        self.assertEqual(report.transactions, 1)
        self.assertEqual(transport.spent, 33_000)
        self.assertEqual(transport.limit, 120_000)
        self.assertEqual(transport.balance, 87_000)
        self.assertEqual(report.over_budget, ())
