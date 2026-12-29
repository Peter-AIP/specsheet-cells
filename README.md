# Specsheet Cells

**English** · [简体中文](README.zh-CN.md)

Hardware engineers can turn ruled PDF datasheets into editable Excel tables, check uncertain values against the original page and follow a cell back to its source crop.

## Try it

Use Python 3.13 in a fresh checkout. Create a virtual environment and activate it with `.venv\Scripts\Activate.bat` in Windows Command Prompt or `. .venv/bin/activate` in a POSIX shell.

```sh
python -m venv .venv
```

After activation, generate a small example and convert it.

```sh
python -m pip install -r requirements.txt reportlab==5.2.0
python sample.py
python specsheet.py example.pdf --pages 1 -o example.xlsx
```

```text
Tables: 1 | Cells to review: 9
```

Open the workbook. The Offset row has a blank MIN, a TYP of 3 and a MAX of 7. The Gain and Supply rows exercise a missing last and middle value. The generated PDF has no vertical rules between these values below the header.

## Review before exporting

Run `python specsheet.py example.pdf` with Tk installed. On Windows, double-click **Open.cmd** after installing into the checkout's .venv. The example generator and tests use ReportLab. For normal use install just requirements.txt.

1. Enter page numbers such as `7,10-12` before opening a file. Prefer short ranges on large documents. Each selected table page is rendered in memory.
2. Choose a table. P10_T1 means the first detected table on PDF page 10, counting from the beginning of the file. Select a row in the cell list or click a cell in the page image. The red outline marks the original area.
3. Select **Only flagged cells** to focus on inferred limits. An amber cell needs checking even if it is blank. Edit the text below the list. Changes turn green. **Restore original** reverts the selected cell.
4. Choose **Export Excel**. Only the workbook is saved. Reopening the PDF starts a new review.

For headless conversion use `python specsheet.py input.pdf --pages 7,10-12 -o result.xlsx`. The CLI refuses to overwrite an existing output and leaves flags for review.

## Evidence in the workbook

Each table gets a sheet. Nonempty cells link to the **Sources** sheet. Empty cells have a comment with their source row. Click a cell address there to return. The index includes the crop, extracted text, any edit and bounding box in PDF points from the top left. Values are stored as literal text to preserve symbols, leading zeros and formula-like strings. The workbook embeds parts of the original document. Handle it with the same care as the PDF.

## How it handles missing limits

The extractor starts with [pdfplumber](https://github.com/jsvine/pdfplumber) grid cells. When a body cell spans the exact MIN/TYP/MAX header band, it assigns each character by its horizontal center in the header grid. It keeps empty positions and marks all projected cells for review. Boundary crossings or inconsistent text raise a stronger warning. For tables with many narrow padding rails, a second grid is considered only when the bounds, row count and limit headers agree. Other detected rectangular spans remain merged.

This is local geometry-based extraction. No OCR, cloud inference or model download is involved. Scanned pages, borderless tables, rotated text, other limit labels, missing lines, complex subscripts and diagrams can be skipped, misread or mistaken for tables. An unflagged value can still be wrong. Verify critical specifications against the original. The viewer edits text, not grid topology. Use a spreadsheet editor for structural changes.

## Verification and provenance

```sh
python -m unittest -v
```

The tests compare ordinary extraction and header projection on the generated fixture, then check merged geometry, edit history, links, page selection and failed exports. The motivating [MinerU issue](https://github.com/opendatalab/MinerU/issues/5952) describes a missing-column failure. No vendor PDFs are included.

[MIT](LICENSE). Dependencies are installed separately under their own licenses. [openpyxl](https://openpyxl.readthedocs.io/) writes the Excel file. [Pillow](https://python-pillow.org/) and pdfplumber's PDFium backend provide the evidence images.
