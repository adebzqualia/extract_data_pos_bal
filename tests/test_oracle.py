"""Tests of the independent reference parser, separate from production rules."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
import unittest

from openpyxl.utils.datetime import CALENDAR_WINDOWS_1900, to_excel

from tools.validate_reference import ExcelError, FormulaParser, ReferenceOracle, equivalent


class FixtureOracle(ReferenceOracle):
    def __init__(self):
        self.epoch = CALENDAR_WINDOWS_1900
        self.values = {"KPI_1": {"A12": Decimal(2026)}, "KPI_2": {}}
        self.cached, self.formats = defaultdict(dict), defaultdict(dict)
        self.memo, self.stack, self._ranges, self.formula_cells = {}, set(), {}, set()
        self.base_rows = []


class OracleTests(unittest.TestCase):
    def setUp(self):
        self.oracle = FixtureOracle()

    def evaluate(self, formula):
        return FormulaParser(formula, self.oracle, "KPI_1").parse()

    def test_arithmetic_and_blank_reference(self):
        self.assertEqual(self.evaluate("=-(2-3-A1)/(4-2)"), Decimal("0.5"))
        self.assertEqual(self.evaluate('="<"&A12'), "<2026")

    def test_zero_denominator_is_excel_error(self):
        self.assertEqual(self.evaluate("=1/0"), ExcelError("#DIV/0!"))

    def test_numeric_criteria_exclude_errors_and_text(self):
        cutoff = Decimal(str(to_excel(datetime(2026, 1, 1), self.oracle.epoch)))
        predicate = self.oracle.criterion("<01/01/2026")
        self.assertTrue(predicate(cutoff - 1))
        self.assertFalse(predicate(cutoff))
        self.assertFalse(predicate(ExcelError("#VALUE!")))
        self.assertFalse(predicate("31/12/2025"))
        self.assertFalse(predicate(None))

    def test_status_comparison_case_insensitive_not_trimmed(self):
        predicate = self.oracle.criterion("No refund")
        self.assertTrue(predicate("No Refund"))
        self.assertFalse(predicate("No Refund "))
        blank = self.oracle.criterion("")
        self.assertTrue(blank(None))
        self.assertTrue(blank(""))
        self.assertFalse(blank(" "))

    def test_date_bounds_preserve_time(self):
        start = Decimal(str(to_excel(datetime(2026, 9, 1), self.oracle.epoch)))
        end = Decimal(str(to_excel(datetime(2026, 9, 30), self.oracle.epoch)))
        self.oracle.base_rows = [(None, Decimal(1), start, None, ""),
                                 (None, Decimal(2), end, None, ""),
                                 (None, Decimal(4), end + Decimal("0.5"), None, "")]
        formula = '=SUMIFS(Base!B:B,Base!C:C,">=01/09/2026",Base!C:C,"<=30/09/2026")'
        self.assertEqual(self.evaluate(formula), Decimal(3))

    def test_edate_clamps_and_drifts(self):
        self.oracle.values["KPI_1"]["A1"] = Decimal(str(to_excel(datetime(2024, 3, 31), self.oracle.epoch)))
        expected = Decimal(str(to_excel(datetime(2024, 1, 29), self.oracle.epoch)))
        self.assertEqual(self.evaluate("=EDATE(EDATE(A1,-1),-1)"), expected)

    def test_formula_injection_not_executed(self):
        with self.assertRaises(ValueError):
            self.evaluate('=__import__("os")')

    def test_date_encodings_equivalent(self):
        self.assertTrue(equivalent("2026-09-30", datetime(2026, 9, 30)))
        self.assertFalse(equivalent("2026-09-30T12:00:00", datetime(2026, 9, 30)))


if __name__ == "__main__":
    unittest.main()
