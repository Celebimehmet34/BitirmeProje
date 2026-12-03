"""Convert a GitHub-flavored Markdown report into a clean A4 PDF using Chrome/Edge."""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path
from markdown_it import MarkdownIt


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  @page {{
    size: A4;
    margin: 15mm 13mm 16mm 13mm;
  }}
  body {{
    font-family: "Segoe UI", "Calibri", Arial, sans-serif;
    font-size: 9.8pt;
    line-height: 1.48;
    color: #1a1d21;
    max-width: 100%;
    margin: 0;
  }}
  h1 {{
    font-size: 16.5pt;
    color: #0f2942;
    border-bottom: 2px solid #0f2942;
    padding-bottom: 6px;
    margin-top: 0;
    margin-bottom: 10px;
  }}
  h2 {{
    font-size: 12.2pt;
    color: #163b5c;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 3px;
    margin-top: 16px;
    margin-bottom: 7px;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.4pt;
    color: #1e4970;
    margin-top: 11px;
    margin-bottom: 4px;
    page-break-after: avoid;
  }}
  p, ul, ol {{
    margin-top: 4px;
    margin-bottom: 7px;
  }}
  li {{
    margin-bottom: 3px;
  }}
  hr {{
    border: none;
    border-top: 1px solid #e2e8f0;
    margin: 12px 0;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }}
  pre {{
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 7px 10px;
    font-size: 8.2pt;
    white-space: pre-wrap;
    word-break: break-all;
    margin: 6px 0 9px 0;
  }}
  pre code {{
    background: transparent;
    padding: 0;
  }}
  blockquote {{
    border-left: 3px solid #163b5c;
    background: #f8fafc;
    margin: 8px 0;
    padding: 6px 10px;
    color: #1e293b;
  }}
  a {{
    color: #1d4ed8;
    text-decoration: none;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 11px 0;
    font-size: 8.1pt;
    table-layout: auto;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 4px 5px;
    vertical-align: top;
    word-wrap: break-word;
  }}
  th {{
    background-color: #eef3f8;
    color: #0f2942;
    font-weight: 600;
  }}
  tr:nth-child(even) td {{
    background-color: #f8fafc;
  }}
  strong {{
    color: #0f172a;
  }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def find_browser() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError("Neither Chrome nor Edge was found for headless PDF rendering.")


def convert_md_to_pdf(md_path: Path, pdf_path: Path):
    text = md_path.read_text(encoding="utf-8")
    md = MarkdownIt("commonmark").enable(["table", "strikethrough"])
    html_body = md.render(text)
    title = md_path.stem.replace("_", " ")
    full_html = HTML_TEMPLATE.format(title=title, body=html_body)

    browser = find_browser()
    with tempfile.TemporaryDirectory() as tmpdir:
        html_file = Path(tmpdir) / f"{md_path.stem}.html"
        html_file.write_text(full_html, encoding="utf-8")
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path.resolve()}",
            html_file.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"PDF conversion failed ({res.returncode}): {res.stderr}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", default=str(Path(__file__).resolve().parent / "UC_DOKU_KARSILASTIRMA_RAPORU_TR.md"))
    parser.add_argument("-o", "--output", default=None)
    args = parser.parse_args()

    md_path = Path(args.input).resolve()
    pdf_path = Path(args.output).resolve() if args.output else md_path.parent / "pdf" / md_path.with_suffix(".pdf").name
    convert_md_to_pdf(md_path, pdf_path)
    print(f"Created PDF: {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
