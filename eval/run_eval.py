from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import CHAT_MODEL, EMBED_MODEL  # noqa: E402
from src.rag import answer_question  # noqa: E402

QUESTIONS_PATH = ROOT / "eval" / "questions.jsonl"
RAW_PATH = ROOT / "eval" / "generations.jsonl"
CSV_PATH = ROOT / "eval" / "generations.csv"
CONFIGS = ["llm_only", "vector", "hybrid"]


def load_questions() -> list[dict[str, Any]]:
    return [json.loads(line) for line in QUESTIONS_PATH.open(encoding="utf-8") if line.strip()]


def retrieval_metrics(question: dict[str, Any], sources: list[dict[str, Any]]) -> dict[str, Any]:
    gold = set(question.get("gold_sections") or [])
    if not gold or not sources:
        return {"hit@3": None, "mrr_rank": None, "mrr": None}
    retrieved = [f"{s['page_id']}::{s['section']}" for s in sources]
    hit = any(item in gold for item in retrieved[:3])
    rank = next((i for i, item in enumerate(retrieved, start=1) if item in gold), None)
    return {
        "hit@3": bool(hit),
        "mrr_rank": rank,
        "mrr": (1.0 / rank) if rank else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--configs", default=",".join(CONFIGS), help="逗号分隔的配置名")
    parser.add_argument("--ids", default="", help="只跑指定题目 id，逗号分隔")
    parser.add_argument("--limit", type=int, default=0, help="只跑前 N 题（调试用）")
    args = parser.parse_args()

    questions = load_questions()
    if args.ids:
        wanted = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in wanted]
    if args.limit:
        questions = questions[: args.limit]
    configs = [c.strip() for c in args.configs.split(",") if c.strip()]
    for config in configs:
        if config not in CONFIGS:
            raise SystemExit(f"未知配置: {config}")

    existing: dict[tuple[str, str], dict[str, Any]] = {}
    if RAW_PATH.exists():
        for line in RAW_PATH.open(encoding="utf-8"):
            if not line.strip():
                continue
            row = json.loads(line)
            existing[(row["id"], row["config"])] = row

    with RAW_PATH.open("a", encoding="utf-8") as fh:
        for question in questions:
            for config in configs:
                key = (question["id"], config)
                if key in existing:
                    continue
                started = time.perf_counter()
                result = answer_question(question["question"], mode=config, top_k=5)
                elapsed = round(time.perf_counter() - started, 2)
                metrics = retrieval_metrics(question, result["sources"])
                record = {
                    "id": question["id"],
                    "question": question["question"],
                    "type": question["type"],
                    "topic": question["topic"],
                    "reference_answer": question["reference_answer"],
                    "gold_pages": question["gold_pages"],
                    "gold_sections": question["gold_sections"],
                    "config": config,
                    "chat_model": CHAT_MODEL,
                    "embed_model": EMBED_MODEL,
                    "answer": result["answer"],
                    "sources": result["sources"],
                    "retrieved_chunks": len(result["sources"]),
                    "retrieved_chunk_ids": [s["chunk_id"] for s in result["sources"]],
                    "retrieved_sections": [f"{s['page_id']}::{s['section']}" for s in result["sources"]],
                    "hit@3": metrics["hit@3"],
                    "mrr_rank": metrics["mrr_rank"],
                    "mrr": metrics["mrr"],
                    "elapsed_s": elapsed,
                }
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
                existing[key] = record
                print(
                    f"{question['id']} {config:8s} hit@3={metrics['hit@3']} "
                    f"mrr_rank={metrics['mrr_rank']} {elapsed}s"
                )

    records = list(existing.values())
    records.sort(key=lambda r: (int(r["id"][1:]), CONFIGS.index(r["config"])))
    rows = []
    for row in records:
        rows.append(
            {
                "id": row["id"],
                "question": row["question"],
                "type": row["type"],
                "topic": row["topic"],
                "config": row["config"],
                "answer": row["answer"],
                "retrieved_chunks": row["retrieved_chunks"],
                "retrieved_chunk_ids": json.dumps(row["retrieved_chunk_ids"], ensure_ascii=False),
                "retrieved_sections": json.dumps(row["retrieved_sections"], ensure_ascii=False),
                "hit@3": row["hit@3"],
                "mrr_rank": row["mrr_rank"],
                "mrr": row["mrr"],
                "elapsed_s": row["elapsed_s"],
            }
        )
    pd.DataFrame(rows).to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"保存 {len(records)} 条生成结果到 {RAW_PATH}")
    print(f"保存清单到 {CSV_PATH}")


if __name__ == "__main__":
    main()
