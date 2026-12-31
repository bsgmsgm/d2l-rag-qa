from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup, Tag
from tqdm import tqdm

from .config import D2L_BASE_URL, PAGES, RAW_DIR
from .http_client import make_session

SESSION = make_session()


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    lines = []
    for line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def keep_pytorch_tabs(main: Tag) -> None:
    """Each D2L page repeats content for four frameworks. Keep only PyTorch."""
    for panel in main.select("div.panel-tabset"):
        panes = panel.select("div.tab-pane")
        if not panes:
            continue
        active = panel.select_one("div.tab-pane.active")
        keep = active or panes[0]
        for pane in panes:
            if pane is not keep:
                pane.decompose()
        for nav in panel.select("ul.nav-tabs"):
            nav.decompose()


def remove_chrome(main: Tag) -> None:
    for node in main.select(
        "script, style, noscript, svg, nav, footer, header.title-block-header, "
        "div.tabset-margin-container, .headerlink, a.anchor-link"
    ):
        node.decompose()


def table_text(table: Tag) -> str:
    rows = []
    for tr in table.find_all("tr"):
        cells = [clean_text(cell.get_text(" ", strip=True)) for cell in tr.find_all(["th", "td"])]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def section_text(sec: Tag, *, root: bool) -> str:
    """Collect block-level text once, including nested h3/h4 subsections."""
    parts: list[str] = []
    for child in sec.children:
        if not isinstance(child, Tag):
            continue
        if child.name in {"script", "style", "nav", "footer"}:
            continue
        if root and child.name == "h2":
            continue
        if child.name == "section":
            block = section_text(child, root=False)
        elif child.name == "table":
            block = table_text(child)
        elif child.name in {"pre", "code"}:
            block = child.get_text("\n", strip=True)
        else:
            block = child.get_text(" ", strip=True)
        block = clean_text(block)
        if block:
            parts.append(block)
    return "\n".join(parts)


def extract_page(html: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    main = soup.find("main") or soup.body
    if main is None:
        raise ValueError(f"页面没有正文: {url}")

    h1 = main.find("h1")
    title = clean_text(h1.get_text(" ", strip=True)) if h1 else clean_text(soup.title.get_text(" ", strip=True) if soup.title else "")
    keep_pytorch_tabs(main)
    remove_chrome(main)
    # The title is metadata, not part of the answerable body.
    for heading in main.select("h1"):
        heading.decompose()

    intro_parts: list[str] = []
    first_level2 = None
    for child in main.children:
        if not isinstance(child, Tag):
            continue
        if child.name == "section" and "level2" in (child.get("class") or []):
            first_level2 = child
            break
        if child.name == "table":
            intro_parts.append(table_text(child))
        else:
            intro_parts.append(child.get_text(" ", strip=True))
    intro = clean_text("\n".join(intro_parts))

    sections: list[dict[str, str]] = []
    if intro and len(intro) >= 40:
        sections.append({"title": "页面概述", "text": intro})

    if first_level2 is None:
        body = section_text(main, root=False)
        if body:
            sections.append({"title": title, "text": body})
    else:
        for sec in main.find_all("section", class_="level2"):
            heading = sec.find(["h2", "h3"], recursive=False)
            if not heading:
                continue
            sec_title = clean_text(heading.get_text(" ", strip=True))
            body = section_text(sec, root=True)
            if body:
                sections.append({"title": sec_title, "text": body})

    return {"url": url, "title": title, "sections": sections}


def crawl_page(page_id: str, path: str) -> dict[str, Any]:
    url = f"{D2L_BASE_URL}/{path}"
    response = SESSION.get(url, timeout=90)
    response.raise_for_status()
    record = extract_page(response.text, url)
    record["id"] = page_id
    record["source"] = "《动手学深度学习》中文版（zh.d2l.ai）"
    record["license"] = "CC BY-SA 4.0（以原站标注为准）"
    return record


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pages: list[dict[str, Any]] = []
    for page_id, path in tqdm(PAGES, desc="抓取 D2L"):
        out = RAW_DIR / f"{page_id}.json"
        if out.exists():
            record = json.loads(out.read_text(encoding="utf-8"))
        else:
            record = crawl_page(page_id, path)
            out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            time.sleep(0.3)
        pages.append(
            {
                "id": record["id"],
                "url": record["url"],
                "title": record["title"],
                "sections": len(record["sections"]),
                "chars": sum(len(s["text"]) for s in record["sections"]),
            }
        )
    (RAW_DIR.parent / "pages_summary.json").write_text(
        json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"抓取完成：{len(pages)} 页，{sum(p['sections'] for p in pages)} 个二级小节，"
          f"{sum(p['chars'] for p in pages)} 字符")


if __name__ == "__main__":
    main()
