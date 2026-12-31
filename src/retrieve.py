from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from .config import CHUNKS_PATH, EMBEDDING_IDS_PATH, EMBEDDINGS_PATH
from .llm import embed
from .text_utils import tokenize


def load_chunks() -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    with CHUNKS_PATH.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


def load_embeddings(chunks: list[dict[str, Any]]) -> np.ndarray:
    matrix = np.load(EMBEDDINGS_PATH)
    ids = json.loads(EMBEDDING_IDS_PATH.read_text(encoding="utf-8"))
    if len(ids) != len(chunks):
        raise ValueError(
            f"向量数量 {len(ids)} 与语料块数量 {len(chunks)} 不一致，请重新运行 src.build_index。"
        )
    if [c["chunk_id"] for c in chunks] != ids:
        raise ValueError("chunk_id 顺序与向量索引不一致，请重新运行 src.build_index。")
    return matrix


class Retriever:
    def __init__(self) -> None:
        self.chunks = load_chunks()
        self.embeddings = load_embeddings(self.chunks)
        self.corpus_tokens = [
            tokenize(f"{c['source_title']} {c['section']} {c['section']} {c['text']}")
            for c in self.chunks
        ]
        self.bm25 = BM25Okapi(self.corpus_tokens)

    @staticmethod
    def _result(chunk: dict[str, Any], **extra: Any) -> dict[str, Any]:
        return {
            "chunk_id": chunk["chunk_id"],
            "page_id": chunk["page_id"],
            "source_title": chunk["source_title"],
            "section": chunk["section"],
            "url": chunk["url"],
            "text": chunk["text"],
            **extra,
        }

    def search_bm25(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        tokens = tokenize(query)
        scores = np.asarray(self.bm25.get_scores(tokens), dtype=np.float32)
        order = np.argsort(-scores)[: max(top_k, 1)]
        return [
            self._result(
                self.chunks[int(i)],
                score=float(scores[int(i)]),
                bm25_score=float(scores[int(i)]),
                bm25_rank=rank,
                vector_score=None,
                vector_rank=None,
                retrieval_mode="bm25",
            )
            for rank, i in enumerate(order, start=1)
        ]

    def search_vector(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        query_vector = np.asarray(embed([query])[0], dtype=np.float32)
        query_vector = query_vector / max(float(np.linalg.norm(query_vector)), 1e-12)
        scores = self.embeddings @ query_vector
        order = np.argsort(-scores)[: max(top_k, 1)]
        return [
            self._result(
                self.chunks[int(i)],
                score=float(scores[int(i)]),
                bm25_score=None,
                bm25_rank=None,
                vector_score=float(scores[int(i)]),
                vector_rank=rank,
                retrieval_mode="vector",
            )
            for rank, i in enumerate(order, start=1)
        ]

    def search_hybrid(
        self,
        query: str,
        top_k: int = 5,
        *,
        rrf_k: int = 60,
        candidate_k: int = 30,
        max_per_section: int = 2,
    ) -> list[dict[str, Any]]:
        """Fuse BM25 and dense rankings with Reciprocal Rank Fusion.

        RRF is score-scale free, so it avoids having to normalize a BM25 score
        and a cosine similarity before combining them.
        """
        lexical = self.search_bm25(query, top_k=max(candidate_k, top_k))
        vector = self.search_vector(query, top_k=max(candidate_k, top_k))
        fused: dict[str, float] = {}
        bm25_rank: dict[str, int] = {}
        vector_rank: dict[str, int] = {}
        bm25_score: dict[str, float] = {}
        vector_score: dict[str, float] = {}
        for rank, item in enumerate(lexical, start=1):
            fused[item["chunk_id"]] = fused.get(item["chunk_id"], 0.0) + 1.0 / (rrf_k + rank)
            bm25_rank[item["chunk_id"]] = rank
            bm25_score[item["chunk_id"]] = item["bm25_score"]
        for rank, item in enumerate(vector, start=1):
            fused[item["chunk_id"]] = fused.get(item["chunk_id"], 0.0) + 1.0 / (rrf_k + rank)
            vector_rank[item["chunk_id"]] = rank
            vector_score[item["chunk_id"]] = item["vector_score"]

        by_id = {c["chunk_id"]: c for c in self.chunks}
        ordered = sorted(fused.items(), key=lambda pair: pair[1], reverse=True)
        results: list[dict[str, Any]] = []
        section_counts: dict[str, int] = {}
        for chunk_id, score in ordered:
            chunk = by_id[chunk_id]
            key = f"{chunk['page_id']}::{chunk['section']}"
            if section_counts.get(key, 0) >= max_per_section:
                continue
            section_counts[key] = section_counts.get(key, 0) + 1
            results.append(
                self._result(
                    chunk,
                    score=float(score),
                    bm25_score=bm25_score.get(chunk_id),
                    bm25_rank=bm25_rank.get(chunk_id),
                    vector_score=vector_score.get(chunk_id),
                    vector_rank=vector_rank.get(chunk_id),
                    retrieval_mode="hybrid",
                    rrf_score=float(score),
                )
            )
            if len(results) >= top_k:
                break
        return results


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()
