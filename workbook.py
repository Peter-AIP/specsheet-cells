"""Write editable data sheets and an embedded cell-by-cell source index."""
import io
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink


def literal(cell, text):
    if len(text) > 32767:
        raise ValueError("Cell exceeds Excel's text limit")
    cell.value = text
    cell.data_type = "s"


def link(cell, sheet, address):
    cell.hyperlink = Hyperlink(ref=cell.coordinate, location=f"'{sheet}'!{address}",
                               tooltip="Jump to source / return to table")


def style(cell, color, header=False):
    cell.fill = PatternFill("solid", fgColor=color)
    cell.alignment = Alignment(wrap_text=True, vertical="center")
    cell.font = Font(name="Calibri", size=11, bold=header,
                     color="FFFFFF" if header else "153955")


def crop(table, cell):
    sx, sy = (p / v for p, v in zip(table.image.size, table.size))
    a, b, x, y = cell.box
    return table.image.crop((int(a*sx), int(b*sy), int(x*sx)+1, int(y*sy)+1))


def export(tables, target):
    target = Path(target)
    if target.suffix.lower() != ".xlsx":
        raise ValueError("Choose an .xlsx file")
    book = Workbook()
    log = book.active
    log.title = "Sources"
    log.freeze_panes = "C2"
    log.append(["Table", "Cell", "Status", "Original crop", "Extracted", "Confirmed edit",
                "PDF bounds (pt, left top right bottom)"])
    for c, width in zip(log[1], [16, 12, 24, 54, 35, 35, 42]):
        log.column_dimensions[c.column_letter].width = width
        style(c, "143754", True)
    log.row_dimensions[1].height = 36
    for table in tables:
        sheet = book.create_sheet(table.name)
        sheet.freeze_panes = "B2"
        sheet.sheet_view.showGridLines = False
        for item in table.cells:
            r, col = item.row+1, item.col+1
            if item.height > 1 or item.width > 1:
                sheet.merge_cells(start_row=r, start_column=col, end_row=r+item.height-1,
                                  end_column=col+item.width-1)
            dest = sheet.cell(r, col)
            index = log.max_row + 1
            status = "Edited" if item.edit is not None else (item.reason or "Extracted")
            color = ("CCF3E3" if item.edit is not None else "FFE4B0" if item.reason
                     else "143754" if r == 1 else "ECF4FA" if r % 2 else "F9FCFF")
            style(dest, color, color == "143754")
            if item.value:
                link(dest, log.title, "A"+str(index))
                literal(dest, item.value)
            dest.comment = Comment(f"{status} | Sources row {index}", "Specsheet Cells")
            dim = sheet.column_dimensions[get_column_letter(col)]
            dim.width = max(dim.width, min(44, len(item.value)//item.width+4))
            sheet.row_dimensions[r].height = max(sheet.row_dimensions[r].height or 0,
                                                 min(160, 32 + 15*(len(item.value)//36)))
            bounds = " ".join(f"{v:.2f}" for v in item.box)
            for j, text in enumerate([table.name, dest.coordinate, status, "", item.text,
                                      item.edit or "", bounds], 1):
                entry = log.cell(index, j)
                if j == 2:
                    link(entry, table.name, dest.coordinate)
                literal(entry, text)
                style(entry, color if color != "143754" else "ECF4FA")
            preview = crop(table, item)
            preview.thumbnail((350, 125))
            stream = io.BytesIO()
            preview.save(stream, format="PNG")
            stream.seek(0)
            log.add_image(Image(stream), "D"+str(index))
            log.row_dimensions[index].height = max(36, preview.height * 0.8+5)
    book.active = 1
    # A failed save must leave an existing workbook intact.
    with NamedTemporaryFile(dir=target.parent, suffix=".xlsx", delete=False) as tmp:
        path = Path(tmp.name)
    try:
        book.save(path)
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)
