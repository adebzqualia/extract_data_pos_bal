"""Meaningful parser/header/error tests using tiny synthetic OOXML fixtures."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

from belgium_kpi.reader import BaseDataError, BaseReader, parse_date, parse_number


def write_fixture(path, rows, sheet_name="Base", date1904=False):
    """Write minimum OOXML directly, without a workbook authoring dependency."""
    cells = []
    for r, values in rows:
        parts = []
        for coordinate, value in values.items():
            if isinstance(value, tuple):
                kind, body = value
                if kind == "f":
                    parts.append(f'<c r="{coordinate}"><f>{escape(body)}</f><v>999</v></c>')
                elif kind == "e":
                    parts.append(f'<c r="{coordinate}" t="e"><v>{escape(body)}</v></c>')
                elif kind == "n":
                    parts.append(f'<c r="{coordinate}"><v>{body}</v></c>')
            elif value is None:
                parts.append(f'<c r="{coordinate}"/>')
            else:
                parts.append(f'<c r="{coordinate}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>')
        cells.append(f'<row r="{r}">{"".join(parts)}</row>')
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>''')
        z.writestr("_rels/.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>''')
        z.writestr("xl/workbook.xml", f'''<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><workbookPr date1904="{int(date1904)}"/><sheets><sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets></workbook>''')
        z.writestr("xl/_rels/workbook.xml.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>''')
        # Deliberately stale dimension tests that the reader does not trust it.
        z.writestr("xl/worksheets/sheet1.xml", f'''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:A1"/><sheetData>{"".join(cells)}</sheetData></worksheet>''')


class NumberTests(unittest.TestCase):
    def test_french_formats_and_accounting(self):
        cases = {"1 234,56": "1234.56", "1\u202f234,56 €": "1234.56", "EUR 1.234,56": "1234.56", "(1 234,56)": "-1234.56", "1 234,56-": "-1234.56", "1,234.56": "1234.56", "1,234": "1.234", "-0,03": "-0.03", "1e3": "1E+3"}
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_number(value), Decimal(expected))
        self.assertIsNone(parse_number(" "))
        self.assertEqual(parse_number(0.1), Decimal("0.1"))

    def test_ambiguous_or_invalid_is_not_zero(self):
        for value in ("1 23", "-", "12%", "bad", float("nan"), True, "(-1)"):
            with self.subTest(value=value), self.assertRaises(BaseDataError):
                parse_number(value)

    def test_dates_preserve_timestamp_and_excel_epoch(self):
        self.assertEqual(parse_date("30/09/2026 12:30"), datetime(2026, 9, 30, 12, 30))
        self.assertEqual(parse_date("2026-09-30T23:59:00"), datetime(2026, 9, 30, 23, 59))
        self.assertEqual(parse_date(1, datetime(1904, 1, 1)), datetime(1904, 1, 2))
        self.assertEqual(parse_date(0), datetime(1899, 12, 30))
        with self.assertRaises(BaseDataError):
            parse_date("2026-09-30T00:00:00Z")


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "input.xlsx"

    def tearDown(self):
        self.tmp.cleanup()

    def test_shifted_header_reordered_columns_and_blank_gap(self):
        write_fixture(self.path, [
            (1, {"A1": "A report heading"}),
            (5, {"B5": "Decision Status", "D5": "  AMOUNT  ", "G5": "Date of positive balance"}),
            (9, {"B9": " Refund_C ", "D9": "1\u00a0234,50", "G9": "30/09/2026 12:30"}),
            (11, {"D11": "2,50", "G11": "01/09/2026"}),
        ])
        with BaseReader(self.path) as reader:
            rows = list(reader)
        self.assertEqual(reader.metadata["header_row"], 5)
        self.assertEqual(reader.metadata["data_rows"], 2)
        self.assertEqual(reader.metadata["blank_rows"], 4)
        self.assertEqual(rows[0].amount, Decimal("1234.50"))
        self.assertEqual(rows[0].positive_date.hour, 12)
        self.assertEqual(rows[0].decision_status, " Refund_C ")
        self.assertEqual(rows[1].decision_status, "")
        self.assertIsNone(rows[0].contract_number)

    def test_formula_inputs_rejected_even_with_cache(self):
        write_fixture(self.path, [(1, {"A1": "Amount", "B1": "Date of positive balance", "C1": "Decision Status"}), (2, {"A2": ("f", "Other!A1"), "B2": "01/09/2026"})])
        with self.assertRaisesRegex(BaseDataError, "Formula inputs"):
            list(BaseReader(self.path))

    def test_error_date_and_blank_date_preserved_distinctly(self):
        write_fixture(self.path, [(1, {"A1": "Amount", "B1": "Date of positive balance", "C1": "Decision Status"}), (2, {"A2": ("n", 0), "B2": ("e", "#VALUE!")}), (3, {"A3": ("n", 12)})])
        reader = BaseReader(self.path)
        rows = list(reader)
        self.assertEqual([r.positive_date_kind for r in rows], ["error", "blank"])
        self.assertEqual(reader.metadata["positive_date_errors"], 1)
        self.assertEqual(reader.metadata["blank_positive_dates"], 1)
        self.assertEqual(reader.issues[0]["count"], 1)

    def test_lenient_row_skips_are_explicit_and_counted(self):
        write_fixture(self.path, [(1, {"A1": "Amount", "B1": "Date of positive balance", "C1": "Decision Status"}), (2, {"A2": "invalid", "B2": "01/09/2026"}), (3, {"A3": "1", "B3": "01/09/2026"})])
        reader = BaseReader(self.path, strict=False)
        self.assertEqual(len(list(reader)), 1)
        self.assertEqual(reader.metadata["invalid_rows"], 1)
        self.assertEqual(reader.issues[0]["code"], "INVALID_ROW_SKIPPED")

    def test_duplicate_and_missing_headers_fail(self):
        write_fixture(self.path, [(1, {"A1": "Amount", "B1": "Amount", "C1": "Date of positive balance", "D1": "Decision Status"})])
        with self.assertRaisesRegex(BaseDataError, "duplicate"):
            list(BaseReader(self.path))
        write_fixture(self.path, [(1, {"A1": "Amount", "B1": "Decision Status"})])
        with self.assertRaisesRegex(BaseDataError, "positive_date"):
            list(BaseReader(self.path, header_row=1))

    def test_explicit_mapping_and_1904_dates(self):
        write_fixture(self.path, [(1, {"A1": "Cash", "B1": "Date of positive balance", "C1": "Decision Status"}), (2, {"A2": "1", "B2": ("n", "1.5")})], date1904=True)
        reader = BaseReader(self.path, column_map={"amount": "Cash"})
        rows = list(reader)
        self.assertEqual(rows[0].positive_date, datetime(1904, 1, 2, 12))
        self.assertEqual(reader.metadata["date_system"], "1904")


if __name__ == "__main__":
    unittest.main()
