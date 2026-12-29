"""Review ruled datasheet tables locally, or export directly from the CLI."""
import argparse
from pathlib import Path

from grid import scan
from workbook import export


def pages(text):
    result = set()
    for token in text.split(",") if text.strip() else []:
        first, sep, last = token.strip().partition("-")
        start, stop = int(first), int(last if sep else first)
        if not 1 <= start <= stop <= 100000:
            raise ValueError("Use page numbers such as 2,4-6")
        result.update(range(start, stop+1))
    return sorted(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="?")
    parser.add_argument("--pages", default="", help="one-based, e.g. 3,6-8")
    parser.add_argument("-o", "--output", type=Path, help="write xlsx without opening the viewer")
    args = parser.parse_args()
    if args.output:
        if not args.pdf:
            parser.error("specify a PDF input")
        if args.output.exists():
            parser.error("output exists: choose a new filename")
        try:
            tables = scan(args.pdf, pages(args.pages))
            export(tables, args.output)
        except Exception as err:
            parser.error(str(err))
        flagged = sum(bool(c.reason) for t in tables for c in t.cells)
        print(f"Tables: {len(tables)} | Cells to review: {flagged}")
    else:
        from viewer import launch
        launch(args.pdf, args.pages)


if __name__ == "__main__":
    main()
