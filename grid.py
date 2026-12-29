"""Recover ruled tables while keeping cell coordinates in PDF points."""
import re
from dataclasses import dataclass

import pdfplumber
from pdfplumber.utils import extract_text


@dataclass
class Cell:
    row: int
    col: int
    box: tuple
    text: str
    height: int = 1
    width: int = 1
    reason: str = ""
    edit: str | None = None

    @property
    def value(self):
        return self.text if self.edit is None else self.edit


@dataclass
class Table:
    name: str
    cells: list[Cell]
    image: object
    size: tuple


def anchors(table, raw):
    for row, values in zip(table.rows[:5], raw[:5]):
        labels = [re.sub(r"[^A-Z]", "", (v or "").upper()) for v in values]
        for i in range(len(labels) - 2):
            if labels[i:i+3] == ["MIN", "TYP", "MAX"]:
                return [row.cells[j] for j in range(i, i+3)]
    return []


def recover(table, chars):
    raw = table.extract()
    limits = anchors(table, raw)
    xs = sorted({box[0] for box in table.cells} | {table.bbox[2]})
    ys = sorted({box[1] for box in table.cells} | {table.bbox[3]})
    cells = []
    for i, row in enumerate(table.rows):
        for j, box in enumerate(row.cells):
            if not box:
                continue
            left, top, right, bottom = box
            h = sum(top <= y < bottom for y in ys)
            w = sum(left <= x < right for x in xs)
            value = (raw[i][j] or "").strip()
            # Section labels span the entire table. Only project exact header spans.
            if (limits and top >= limits[0][3] and w == 3
                    and left == limits[0][0] and right == limits[-1][2]):
                groups = [[], [], []]
                ambiguous = False
                for ch in chars:
                    x = (ch["x0"] + ch["x1"]) / 2
                    y = (ch["top"] + ch["bottom"]) / 2
                    if not (left <= x < right and top <= y < bottom):
                        continue
                    for k, (a, _, b, _) in enumerate(limits):
                        if a <= x < b:
                            groups[k].append(ch)
                            if ch["text"].strip() and (ch["x0"] < a-0.25 or ch["x1"] > b+0.25):
                                ambiguous = True
                            break
                parts = [extract_text(g).strip() if g else "" for g in groups]
                if "".join("".join(parts).split()) != "".join(value.split()):
                    ambiguous = True
                for k, (a, _, b, _) in enumerate(limits):
                    cells.append(Cell(i, j+k, (a, top, b, bottom), parts[k], h, 1,
                                      "Boundary conflict" if ambiguous else "Header projection"))
            else:
                reason = ""
                if limits and top >= limits[0][3] and left >= limits[0][0] and right <= limits[-1][2]:
                    if w > 1 or re.fullmatch(r"(?:mV|V|mA|A|µA|dB|MHz|Hz|°C)", value):
                        reason = "Check span or unit"
                cells.append(Cell(i, j, box, value, h, w, reason))
    return cells


def ruled_tables(page):
    alternatives = None
    for table in page.find_tables():
        # Filled padding rectangles can masquerade as narrow empty columns.
        first = table.rows[0].cells
        if sum(bool(box and box[2]-box[0] < 6) for box in first) >= 4:
            if alternatives is None:
                alternatives = page.find_tables({"snap_x_tolerance": 6})
            for other in alternatives:
                if (len(other.rows) == len(table.rows)
                        and all(abs(a-b) < 2 for a, b in zip(table.bbox, other.bbox))
                        and anchors(other, other.extract())):
                    table = other
                    break
        yield table


def scan(filename, pages=None):
    tables = []
    with pdfplumber.open(filename) as doc:
        selected = sorted(set(pages)) if pages else range(1, len(doc.pages)+1)
        for number in selected:
            if not 1 <= number <= len(doc.pages):
                raise ValueError(f"Page {number} outside document")
            page = doc.pages[number-1]
            image = None
            for index, table in enumerate(ruled_tables(page), 1):
                if len(table.rows) < 2 or len(table.columns) < 2:
                    continue
                cells = recover(table, page.chars)
                if not any(c.text for c in cells):
                    continue
                if image is None:
                    image = page.to_image(resolution=144, force_mediabox=True).original
                x0, y0 = page.bbox[:2]
                for c in cells:
                    a, b, x, y = c.box
                    c.box = (a-x0, b-y0, x-x0, y-y0)
                tables.append(Table(f"P{number}_T{index}", cells, image,
                                    (page.width, page.height)))
            page.close()
    if not tables:
        raise ValueError("No ruled tables with selectable text on these pages")
    return tables
