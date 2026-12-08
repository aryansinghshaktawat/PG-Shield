#!/usr/bin/env python3
"""Export REPORT.md to a submission-ready REPORT.pdf using Chrome headless."""

import html
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "REPORT.md"
HTML_OUT = ROOT / ".report_export.html"
PDF_OUT = ROOT / "REPORT.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: A4; margin: 19mm 17mm 18mm; }
* { box-sizing: border-box; }
body { margin: 0; color: #1b2533;
       font: 10.4pt/1.45 "Calibri", "Carlito", Arial, sans-serif; }
h1, h2, h3 { color: #12355b; line-height: 1.18; }
h1 { font-size: 30pt; margin: 0 0 2mm; }
h1 + h3 { font-size: 14pt; color: #48617c; font-weight: 500;
          margin: 0 0 10mm; }
h2 { font-size: 15.5pt; margin: 0 0 4mm; padding-bottom: 2mm;
     border-bottom: 1px solid #c9d4df; break-before: page; }
h3 { font-size: 11.6pt; margin: 6mm 0 2mm; }
p { margin: 0 0 2.4mm; }
ul, ol { margin: 1.5mm 0 3mm 5mm; padding-left: 5mm; }
li { margin: 0.8mm 0; }
hr { border: 0; border-top: 1px solid #dce3eb; margin: 6mm 0; }
table { width: 100%; border-collapse: collapse; margin: 3mm 0 4mm;
        font-size: 8.9pt; break-inside: avoid; }
th { background: #eaf1f8; color: #12355b; text-align: left; }
th, td { border: 1px solid #c9d4df; padding: 1.6mm; vertical-align: top; }
code { font-family: "Courier New", monospace; font-size: 8.8pt; }
pre { background: #f5f8fb; border: 1px solid #dce3eb; padding: 2.5mm;
      font-size: 8.2pt; line-height: 1.35; white-space: pre-wrap;
      break-inside: avoid; }
img { display: block; max-width: 100%; max-height: 165mm; margin: 4mm auto 1.5mm;
      border: 1px solid #ccd5de; break-inside: avoid; }
blockquote { margin: 3mm 0; padding: 2.5mm 4mm; background: #f5f8fb;
             border-left: 3px solid #b9c9d8; color: #40515f; }
a { color: #245c93; text-decoration: none; }
.cover { padding-top: 62mm; }
.cover h1, .cover h3 { text-align: center; }
.cover h1 { font-size: 34pt; margin-bottom: 4mm; }
.cover h3 { margin-bottom: 14mm; }
.cover table { font-size: 10pt; }
.cover thead { display: none; }
.cover > p { text-align: center; color: #526579; }
"""


def main():
    source = SRC.read_text(encoding="utf-8")
    cover_md, body_md = source.split("\n---\n", 1)

    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    cover_html = md.convert(cover_md)
    md.reset()
    body_html = md.convert(body_md)

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PG-Shield — PBL Assignment 2 Report</title>
<style>{CSS}</style></head>
<body>
<div class="cover">{cover_html}</div>
{body_html}
</body></html>"""
    HTML_OUT.write_text(doc, encoding="utf-8")

    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        "--user-data-dir=/private/var/folders/wc/xb3mlbw13v9gw_wcfjlpql0w0000gn/T/opencode/chrome-report",
        "--virtual-time-budget=8000",
        f"--print-to-pdf={PDF_OUT}", HTML_OUT.as_uri(),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    HTML_OUT.unlink(missing_ok=True)
    print(f"wrote {PDF_OUT}")


if __name__ == "__main__":
    sys.exit(main())
