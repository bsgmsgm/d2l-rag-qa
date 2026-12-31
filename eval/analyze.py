from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results.csv"
CHUNKS = ROOT / "data" / "chunks.jsonl"
FIGURES = ROOT / "figures"
METRICS = ROOT / "eval" / "metrics.json"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def as_bool(value):
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes"}


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RESULTS)
    for col in ("hit@3", "cited_correct", "refused"):
        df[col] = df[col].map(as_bool)

    metrics: dict = {"in_domain": {}, "out_of_domain": {}, "counts": {}}
    for config in ("llm_only", "vector", "hybrid"):
        inside = df[(df["config"] == config) & (df["type"] == "in_domain")]
        outside = df[(df["config"] == config) & (df["type"] == "out_of_domain")]
        metrics["in_domain"][config] = {
            "n": int(len(inside)),
            "mean_score": round(float(inside["score"].mean()), 4),
            "hit@3": round(float(inside["hit@3"].dropna().astype(float).mean()), 4)
            if inside["hit@3"].notna().any()
            else None,
            "mrr": round(float(inside["mrr"].dropna().astype(float).mean()), 4)
            if inside["mrr"].notna().any()
            else None,
            "citation_rate": round(float(inside["cited_correct"].dropna().astype(float).mean()), 4)
            if inside["cited_correct"].notna().any()
            else None,
            "refusal_rate": round(float(inside["refused"].astype(float).mean()), 4),
        }
        metrics["out_of_domain"][config] = {
            "n": int(len(outside)),
            "refusal_rate": round(float(outside["refused"].astype(float).mean()), 4),
            "mean_score": round(float(outside["score"].mean()), 4),
        }
    metrics["counts"] = {
        "questions": int(df["id"].nunique()),
        "answers": int(len(df)),
        "configs": 3,
    }
    METRICS.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    labels = ["纯 LLM", "向量 RAG", "混合 RAG"]
    keys = ["llm_only", "vector", "hybrid"]
    colors = ["#8C8C8C", "#4C78A8", "#F58518"]

    scores = [metrics["in_domain"][k]["mean_score"] for k in keys]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    bars = ax.bar(labels, scores, color=colors, width=0.58)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("课程内 20 题平均得分")
    ax.set_title("三种配置的课程内答案正确性")
    for bar, value in zip(bars, scores):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.025, f"{value:.3f}", ha="center")
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_eval_accuracy.png", dpi=300)
    plt.close(fig)

    retrieval_keys = ["vector", "hybrid"]
    retrieval_labels = ["向量 RAG", "混合 RAG"]
    hit3 = [metrics["in_domain"][k]["hit@3"] for k in retrieval_keys]
    mrr = [metrics["in_domain"][k]["mrr"] for k in retrieval_keys]
    cite = [metrics["in_domain"][k]["citation_rate"] for k in retrieval_keys]
    x = range(len(retrieval_keys))
    width = 0.25
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.bar([i - width for i in x], hit3, width, label="Hit@3", color="#4C78A8")
    ax.bar(list(x), mrr, width, label="MRR", color="#F58518")
    ax.bar([i + width for i in x], cite, width, label="引用命中率", color="#54A24B")
    ax.set_xticks(list(x))
    ax.set_xticklabels(retrieval_labels)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("得分")
    ax.set_title("向量检索与混合检索的检索与引用指标")
    ax.legend(loc="lower right", ncol=1)
    for i, (a, b, c) in enumerate(zip(hit3, mrr, cite)):
        ax.text(i - width, a + 0.025, f"{a:.2f}", ha="center", fontsize=8)
        ax.text(i, b + 0.025, f"{b:.2f}", ha="center", fontsize=8)
        ax.text(i + width, c + 0.025, f"{c:.2f}", ha="center", fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_eval_retrieval.png", dpi=300)
    plt.close(fig)

    refusal = [metrics["out_of_domain"][k]["refusal_rate"] for k in keys]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    bars = ax.bar(labels, refusal, color=colors, width=0.58)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("域外 5 题拒答率")
    ax.set_title("三种配置的域外问题拒答率")
    for bar, value in zip(bars, refusal):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.025, f"{value:.2f}", ha="center")
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_eval_refusal.png", dpi=300)
    plt.close(fig)

    lengths = [
        json.loads(line)["char_count"]
        for line in CHUNKS.open(encoding="utf-8")
        if line.strip()
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.hist(lengths, bins=30, color="#4C78A8", edgecolor="white")
    ax.axvline(pd.Series(lengths).median(), color="#F58518", linestyle="--", linewidth=1.5,
               label=f"中位数 {pd.Series(lengths).median():.0f}")
    ax.set_xlabel("语料块字符数")
    ax.set_ylabel("块数")
    ax.set_title("语料块长度分布")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_chunk_lengths.png", dpi=300)
    plt.close(fig)

    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print("图表已保存到", FIGURES)


if __name__ == "__main__":
    main()
