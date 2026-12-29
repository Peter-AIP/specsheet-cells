import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pdfplumber
from openpyxl import load_workbook
from reportlab.pdfgen.canvas import Canvas

from grid import scan
from sample import create
from specsheet import pages
from workbook import export


class Conversion(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.pdf = Path(folder.name) / "sheet.pdf"
        self.out = self.pdf.with_suffix(".xlsx")
        create(self.pdf)

    def test_empty_limit_positions(self):
        with pdfplumber.open(self.pdf) as doc:
            self.assertEqual(doc.pages[0].extract_table()[1][1], "3 7")
        table = scan(self.pdf)[0]
        limits = [c for c in table.cells if c.reason]
        self.assertEqual([c.text for c in limits],
                         ["", "3", "7", "65", "100", "", "2", "", "5"])
        self.assertEqual(len({c.box for c in limits}), 9)

    def test_edit_link_crop_and_literal(self):
        tables = scan(self.pdf)
        tables[0].cells[7].edit = "=1+1"
        export(tables, self.out)
        book = load_workbook(self.out)
        self.addCleanup(book.close)
        sheet = book.active
        self.assertEqual(sheet["C2"].data_type, "s")
        self.assertEqual(sheet["C2"].value, "=1+1")
        self.assertEqual(sheet["C2"].hyperlink.location, "'Sources'!A9")
        self.assertEqual(book["Sources"]["B9"].hyperlink.location, "'P1_T1'!C2")
        self.assertEqual(book["Sources"]["E9"].value, "3")
        self.assertEqual(book["Sources"]["F9"].data_type, "s")
        self.assertIsNone(sheet["B2"].value)
        self.assertEqual(len(book["Sources"]._images), 20)

    def test_preserve_merged_rows_and_columns(self):
        pdf = Canvas(str(self.pdf), pagesize=(300, 300))
        for y in (100, 180, 220):
            pdf.line(30, y, 270, y)
        pdf.line(120, 140, 270, 140)
        for x in (30, 120, 270):
            pdf.line(x, 100, x, 220)
        pdf.line(190, 100, 190, 180)
        pdf.drawString(130, 195, "Conditions")
        pdf.drawString(40, 150, "Supply")
        pdf.save()
        export(scan(self.pdf), self.out)
        book = load_workbook(self.out)
        self.addCleanup(book.close)
        self.assertEqual({str(r) for r in book.active.merged_cells.ranges}, {"A2:A3", "B1:C1"})

    def test_page_selection(self):
        self.assertEqual(pages("3,1-3"), [1, 2, 3])
        for bad in ("0", "4-2", "x", "1,"):
            with self.assertRaises(ValueError):
                pages(bad)
        with self.assertRaises(ValueError):
            scan(self.pdf, [2])

    def test_missing_table(self):
        pdf = Canvas(str(self.pdf))
        pdf.drawString(80, 500, "No table")
        pdf.save()
        with self.assertRaisesRegex(ValueError, "No ruled"):
            scan(self.pdf)

    def test_export_failure_preserves_file(self):
        self.out.write_bytes(b"original")
        tables = scan(self.pdf)
        tables[0].cells[0].edit = "x"*32768
        with self.assertRaises(ValueError):
            export(tables, self.out)
        self.assertEqual(self.out.read_bytes(), b"original")

    def test_cli(self):
        cmd = [sys.executable, "specsheet.py", str(self.pdf), "--pages", "1", "-o", str(self.out)]
        self.assertEqual(subprocess.check_output(cmd, text=True).strip(),
                         "Tables: 1 | Cells to review: 9")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
