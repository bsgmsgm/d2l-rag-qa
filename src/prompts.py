from __future__ import annotations

from typing import Any

RAG_SYSTEM = """你是《动手学深度学习》课程答疑助手。你只能依据用户提供的【参考资料】回答，不得使用参考资料之外的知识。

必须遵守：
1. 每个事实性结论后面标注对应资料编号，例如 [1] 或 [2][3]。
2. 如果参考资料没有足够信息回答问题，只回复“资料中未提及”，可以另起一行建议用户查看原书相关章节；不要补充资料之外的答案。
3. 不要编造公式、数字、实验结论或 API；资料中没有的内容不要猜测。
4. 用中文回答，先给结论，再给依据，条理清晰。"""

LLM_ONLY_SYSTEM = """你是《动手学深度学习》课程答疑助手。请用中文回答，条理清晰，先给结论再解释。若不确定，请明确说明。"""


def context_block(chunks: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        lines.append(
            f"[{index}] 来源：《{chunk['source_title']}》/ {chunk['section']}\n{chunk['text']}"
        )
    return "\n\n".join(lines)


def build_rag_messages(question: str, chunks: list[dict[str, Any]]) -> list[dict[str, str]]:
    user = (
        "【参考资料】\n"
        + context_block(chunks)
        + f"\n\n【问题】\n{question}\n\n请严格依据以上资料回答，并标注引用编号。"
    )
    return [
        {"role": "system", "content": RAG_SYSTEM},
        {"role": "user", "content": user},
    ]


def build_llm_only_messages(question: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": LLM_ONLY_SYSTEM},
        {"role": "user", "content": question},
    ]
