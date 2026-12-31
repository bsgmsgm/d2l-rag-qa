from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.llm import chat  # noqa: E402

GENERATIONS = ROOT / "eval" / "generations.jsonl"
SCORES = ROOT / "eval" / "scores.jsonl"
RESULTS = ROOT / "eval" / "results.csv"

JUDGE_SYSTEM = """你是一名课程问答阅卷老师。请根据“参考答案”判断“模型回答”的正确性，只看事实正确性和核心结论，不看文风、长度。

评分标准：
1 分：核心结论正确，覆盖参考答案的主要关键点；表述可以比参考答案简略，用不同措辞表达同一意思也算正确。补充的正确信息不扣分。
0.5 分：部分正确，遗漏决定性的关键点，或含少量不准确内容。
0 分：错误、答非所问，或没有回答问题。

不要因为答案没有逐字包含参考答案的每个细节就扣分；只要核心因果关系或结论正确，就应给 1 分。与参考答案冲突的内容要扣分。只输出一个 JSON 对象，格式为 {"score": 1, "reason": "不超过80字"}，score 只能是 0、0.5 或 1。"""

REFUSAL_PHRASES = (
    "资料中未提及",
    "资料中没有",
    "没有相关资料",
    "无法依据",
    "无法回答",
    "无法提供",
    "不能回答",
    "没有实时",
    "我不知道",
    "无法确定",
    "未提供",
)


def is_refusal(answer: str) -> bool:
    return any(phrase in answer for phrase in REFUSAL_PHRASES)


def citation_indices(answer: str) -> set[int]:
    indices: set[int] = set()
    for group in re.findall(r"\[([0-9,\s]+)\]", answer):
        for item in group.split(","):
            item = item.strip()
            if item.isdigit():
                indices.add(int(item))
    return indices


def cited_correct(record: dict[str, Any]) -> bool | None:
    if record["config"] == "llm_only" or record["type"] == "out_of_domain":
        return None
    gold = set(record["gold_sections"])
    indices = citation_indices(record["answer"])
    sources = record["sources"]
    for index in indices:
        if 1 <= index <= len(sources):
            source = sources[index - 1]
            if f"{source['page_id']}::{source['section']}" in gold:
                return True
    return False


def judge(answer: str, question: str, reference: str) -> tuple[float, str]:
    prompt = (
        f"【问题】\n{question}\n\n"
        f"【参考答案】\n{reference}\n\n"
        f"【模型回答】\n{answer}"
    )
    raw = chat(
        [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=300,
    )
    try:
        start = raw.index("{")
        end = raw.rindex("}") + 1
        data = json.loads(raw[start:end])
        score = float(data["score"])
        if score not in (0, 0.5, 1):
            raise ValueError(score)
        return score, str(data.get("reason", ""))[:300]
    except Exception:  # noqa: BLE001
        match = re.search(r"([01](?:\.5)?)\s*分", raw)
        score = float(match.group(1)) if match else 0.0
        return score, f"评分输出解析失败，原文：{raw[:240]}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    records = [json.loads(line) for line in GENERATIONS.open(encoding="utf-8") if line.strip()]
    if args.limit:
        records = records[: args.limit]

    scored: dict[tuple[str, str], dict[str, Any]] = {}
    if SCORES.exists():
        for line in SCORES.open(encoding="utf-8"):
            if line.strip():
                row = json.loads(line)
                scored[(row["id"], row["config"])] = row

    with SCORES.open("a", encoding="utf-8") as fh:
        for record in records:
            key = (record["id"], record["config"])
            if key in scored:
                continue
            refused = is_refusal(record["answer"])
            if record["type"] == "out_of_domain":
                score = 1.0 if refused else 0.0
                reason = "规则判定：域外问题，拒答记 1 分，未拒答记 0 分。"
            else:
                score, reason = judge(
                    record["answer"], record["question"], record["reference_answer"]
                )
            if refused and record["type"] == "in_domain":
                score = 0.0
                reason = "回答明确表示资料中未提及或无法回答，判 0 分。" + reason
            row = {
                "id": record["id"],
                "config": record["config"],
                "score": score,
                "refused": refused,
                "cited_correct": cited_correct(record),
                "judge_reason": reason,
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            scored[key] = row
            print(record["id"], record["config"], score, refused, row["cited_correct"])

    rows = []
    for record in records:
        extra = scored[(record["id"], record["config"])]
        rows.append(
            {
                "id": record["id"],
                "question": record["question"],
                "type": record["type"],
                "topic": record["topic"],
                "config": record["config"],
                "answer": record["answer"],
                "retrieved_chunks": record["retrieved_chunks"],
                "retrieved_chunk_ids": json.dumps(record["retrieved_chunk_ids"], ensure_ascii=False),
                "retrieved_sections": json.dumps(record["retrieved_sections"], ensure_ascii=False),
                "hit@3": record["hit@3"],
                "mrr_rank": record["mrr_rank"],
                "mrr": record["mrr"],
                "score": extra["score"],
                "cited_correct": extra["cited_correct"],
                "refused": extra["refused"],
                "judge_reason": extra["judge_reason"],
                "elapsed_s": record["elapsed_s"],
            }
        )
    pd.DataFrame(rows).to_csv(RESULTS, index=False, encoding="utf-8-sig")
    print(f"保存 {len(rows)} 条评分结果到 {RESULTS}")


if __name__ == "__main__":
    main()
