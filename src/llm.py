from __future__ import annotations

import json
import time
from typing import Any, Iterable

import requests

from .config import API_KEY, CHAT_MODEL, EMBED_MODEL, SILICONFLOW_BASE_URL
from .http_client import make_session

_SESSION = make_session()


class LLMError(RuntimeError):
    pass


def _post(path: str, payload: dict[str, Any], timeout: int = 120) -> dict[str, Any]:
    if not API_KEY:
        raise LLMError("缺少 SILICONFLOW_API_KEY，请先在 .env 中填写。")
    url = f"{SILICONFLOW_BASE_URL}{path}"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            response = _SESSION.post(url, headers=headers, json=payload, timeout=timeout)
            if response.status_code in (429, 500, 502, 503, 504):
                raise LLMError(f"HTTP {response.status_code}: {response.text[:200]}")
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < 2:
                time.sleep(2**attempt)
    raise LLMError(f"请求失败: {last_error}")


def chat(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 800,
    model: str | None = None,
) -> str:
    data = _post(
        "/chat/completions",
        {
            "model": model or CHAT_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
    )
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as exc:
        raise LLMError(f"响应缺少 choices: {json.dumps(data, ensure_ascii=False)[:300]}") from exc


def embed(texts: Iterable[str], *, batch_size: int = 16, model: str | None = None) -> list[list[float]]:
    texts = list(texts)
    vectors: list[list[float]] = []
    for offset in range(0, len(texts), batch_size):
        batch = texts[offset : offset + batch_size]
        data = _post(
            "/embeddings",
            {"model": model or EMBED_MODEL, "input": batch},
            timeout=120,
        )
        items = sorted(data["data"], key=lambda item: item["index"])
        vectors.extend(item["embedding"] for item in items)
    return vectors
