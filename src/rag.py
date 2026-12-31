from __future__ import annotations

from typing import Any

from .llm import chat
from .prompts import build_llm_only_messages, build_rag_messages
from .retrieve import get_retriever

VALID_MODES = {
    "llm_only": "纯 LLM（不使用知识库）",
    "bm25": "BM25 关键词 RAG",
    "vector": "向量 RAG",
    "hybrid": "混合 RAG（BM25 + 向量 + RRF）",
}


def retrieve(question: str, mode: str, top_k: int = 5) -> list[dict[str, Any]]:
    retriever = get_retriever()
    if mode == "bm25":
        return retriever.search_bm25(question, top_k=top_k)
    if mode == "vector":
        return retriever.search_vector(question, top_k=top_k)
    if mode == "hybrid":
        return retriever.search_hybrid(question, top_k=top_k)
    return []


def answer_question(
    question: str,
    *,
    mode: str = "hybrid",
    top_k: int = 5,
    temperature: float = 0.2,
    max_tokens: int = 900,
) -> dict[str, Any]:
    if mode not in VALID_MODES:
        raise ValueError(f"未知检索模式: {mode}")
    sources = retrieve(question, mode, top_k) if mode != "llm_only" else []
    if mode == "llm_only":
        messages = build_llm_only_messages(question)
    else:
        messages = build_rag_messages(question, sources)
    answer = chat(messages, temperature=temperature, max_tokens=max_tokens)
    return {"question": question, "mode": mode, "top_k": top_k, "answer": answer, "sources": sources}
