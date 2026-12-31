from __future__ import annotations

import json
import re
from pathlib import Path
from statistics import mean, median
from typing import Any

import numpy as np
from tqdm import tqdm

from .config import (
    CHUNKS_PATH,
    DATA_DIR,
    EMBEDDING_IDS_PATH,
    EMBEDDINGS_PATH,
    RAW_DIR,
    STATS_PATH,
)
from .llm import embed

MAX_CHARS = 600
OVERLAP = 80
MIN_CHARS = 30


def split_text(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(text) <= max_chars:
        return [text] if text else []
    parts: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            # Prefer a nearby sentence boundary, but keep at least 60% of the window.
            floor = start + int(max_chars * 0.6)
            boundary = max(
                text.rfind(ch, floor, end) for ch in ("。", "！", "？", "；", "!", "?", ";")
            )
            if boundary != -1:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            parts.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return parts


def chunks_from_raw(raw: dict[str, Any]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for sec_index, section in enumerate(raw.get("sections", [])):
        texts = split_text(section["text"])
        for part, text in enumerate(texts):
            if len(text) < MIN_CHARS:
                continue
            chunks.append(
                {
                    "chunk_id": f"{raw['id']}::s{sec_index:02d}::c{part:02d}",
                    "page_id": raw["id"],
                    "source_title": raw["title"],
                    "section": section["title"],
                    "url": raw["url"],
                    "text": text,
                    "char_count": len(text),
                }
            )
    return chunks


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_files = sorted(RAW_DIR.glob("*.json"))
    chunks: list[dict[str, Any]] = []
    for path in tqdm(raw_files, desc="切分"):
        raw = json.loads(path.read_text(encoding="utf-8"))
        chunks.extend(chunks_from_raw(raw))

    CHUNKS_PATH.write_text(
        "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks),
        encoding="utf-8",
    )

    lengths = [len(c["text"]) for c in chunks]
    stats = {
        "pages": len(raw_files),
        "chunks": len(chunks),
        "chars_total": sum(lengths),
        "chunk_min": min(lengths) if lengths else 0,
        "chunk_median": median(lengths) if lengths else 0,
        "chunk_mean": round(mean(lengths), 1) if lengths else 0,
        "chunk_max": max(lengths) if lengths else 0,
        "max_chars_target": MAX_CHARS,
        "overlap": OVERLAP,
        "note": "按二级标题(h2)聚合小节，仅在 PyTorch 标签内取正文；超 600 字按 80 字重叠切分。",
    }
    STATS_PATH.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    # Embed section title + body so the title semantics are part of the vector.
    texts = [f"{c['source_title']} {c['section']}\n{c['text']}" for c in chunks]
    vectors: list[list[float]] = []
    for offset in tqdm(range(0, len(texts), 16), desc="生成向量"):
        vectors.extend(embed(texts[offset : offset + 16]))
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.clip(norms, 1e-12, None)
    np.save(EMBEDDINGS_PATH, matrix)
    EMBEDDING_IDS_PATH.write_text(
        json.dumps([c["chunk_id"] for c in chunks], ensure_ascii=False), encoding="utf-8"
    )
    print(f"向量完成：{matrix.shape}")


if __name__ == "__main__":
    main()
