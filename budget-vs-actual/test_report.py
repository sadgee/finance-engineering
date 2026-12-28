"""Regression tests for the synthetic dataset after setup_database.py."""
import sqlite3
import unittest
from pathlib import Path

from build_dashboard import extract


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent / "sap-fpa-dataset-main/data/finance_analytics.db"
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            cls.rows = extract(db)
        finally:
            db.close()

    def test_coverage(self):
        self.assertEqual(len(self.rows), 4320)
        self.assertEqual({(r[0], r[2]) for r in self.rows},
                         {(c, y) for c in (1000, 2000, 3000) for y in range(2022, 2026)})

    def test_annual_controls_in_cents(self):
        for company, year, budget, actual in (
            (2000, 2025, 14593284290, 14016395282),
            (3000, 2024, 11306073167, 10982685969),
        ):
            rows = [r for r in self.rows if r[0] == company and r[2] == year]
            self.assertEqual(sum(r[9] for r in rows), budget)
            self.assertEqual(sum(r[10] for r in rows), actual)

    def test_travel_reversal_in_cents(self):
        rows = [r for r in self.rows if r[0] == 2000 and r[2] == 2025
                and r[5] == 20000008 and r[7] == 700000]
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(r[10] > r[9] for r in rows), 11)
        october = next(r for r in rows if r[3] == 10)
        self.assertEqual(october[9:], [74247944, 68671352, -22947381])


if __name__ == "__main__":
    unittest.main()
