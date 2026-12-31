from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report" / "课程答疑助手_实验报告.docx"
LO_PDF = ROOT / "report" / "_lo.pdf"
OUT = ROOT / "report" / "_pdf_variant.docx"

reader = PdfReader(LO_PDF)
page_map: dict[str, int] = {}


def walk(items) -> None:
    for item in items:
        if isinstance(item, list):
            walk(item)
        else:
            title = item.get("/Title")
            page = item.get("/Page")
            if title and page is not None:
                # Front matter is 5 pages: cover, abstract, and 3 TOC pages.
                page_map[str(title)] = reader.get_page_number(page) + 1 - 5


walk(reader.outline)
print("mapped", len(page_map), "headings")

doc = Document(SOURCE)
toc_paragraphs = [p for p in doc.paragraphs if p.style.name.startswith("toc")]
print("old toc entries", len(toc_paragraphs))

entries: list[tuple[str, str]] = []
missing: list[str] = []
for p in toc_paragraphs:
    parts = p.text.split("\t")
    if len(parts) >= 3:
        label = f"{parts[0]} {parts[1]}"
        number = parts[0]
        title = parts[1]
        new_page = page_map.get(label)
        if new_page is None:
            missing.append(label)
            new_page = parts[-1]
        entries.append((p.style.name, f"{number}\t{title}\t{new_page}"))
    elif len(parts) == 2:
        label = parts[0]
        new_page = page_map.get(label)
        if new_page is None:
            missing.append(label)
            new_page = parts[1]
        entries.append((p.style.name, f"{label}\t{new_page}"))
    else:
        missing.append(p.text)

if missing:
    print("MISSING", missing)

first_toc = toc_paragraphs[0]
for style_name, text in entries:
    first_toc.insert_paragraph_before(text, style=style_name)

for p in toc_paragraphs:
    p._element.getparent().remove(p._element)

# The PDF layout is 56 pages; the Word layout is 41 pages.  This variant is
# only for rendering the PDF, and its TOC numbers are synchronized to the
# LibreOffice pagination.
for section in doc.sections:
    for t in section.footer._element.iter(qn("w:t")):
        if t.text and "41" in t.text:
            t.text = t.text.replace("41", str(len(reader.pages)))

doc.save(OUT)
print("saved", OUT, "total pages", len(reader.pages))
print("new toc entries", len(entries))
