"""Generate an original datasheet excerpt for repeatable local checks."""
from reportlab.pdfgen.canvas import Canvas


def create(path):
    pdf = Canvas(str(path), pagesize=(460, 260), invariant=True)
    pdf.setTitle("Limit columns")
    pdf.drawString(30, 222, "Sensor limits  /  Example only")
    for y in (80, 110, 140, 170, 200):
        pdf.line(30, y, 430, y)
    for x in (30, 150, 360, 430):
        pdf.line(x, 80, x, 200)
    for x in (220, 290):
        pdf.line(x, 170, x, 200)
    for x, text in zip((38, 170, 240, 310, 375), ("Parameter", "MIN", "TYP", "MAX", "UNIT")):
        pdf.drawString(x, 181, text)
    for y, row in [(151, ("Offset", "", "3", "7", "mV")),
                   (121, ("Gain", "65", "100", "", "dB")),
                   (91, ("Supply", "2", "", "5", "V"))]:
        for x, text in zip((38, 170, 240, 310, 375), row):
            pdf.drawString(x, y, text)
    pdf.save()


if __name__ == "__main__":
    from pathlib import Path
    target = Path("example.pdf")
    if target.exists():
        raise SystemExit("Choose a fresh directory or rename example.pdf")
    create(target)
