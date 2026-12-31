from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, title, subtitle="", color="#EAF2FB", edge="#4C78A8", title_size=12, sub_size=9):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.006,rounding_size=0.018",
        linewidth=1.4, edgecolor=edge, facecolor=color, zorder=2,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h * 0.67, title, ha="center", va="center", fontsize=title_size, fontweight="bold", zorder=3)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.31, subtitle, ha="center", va="center", fontsize=sub_size, color="#333333", zorder=3)


def arrow(ax, x1, y1, x2, y2, text="", color="#555555", style="-|>", rad=0.0, fontsize=9):
    patch = FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle=style, mutation_scale=14,
        linewidth=1.5, color=color, connectionstyle=f"arc3,rad={rad}", zorder=4,
    )
    ax.add_patch(patch)
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.2, text, ha="center", va="bottom", fontsize=fontsize, color=color, zorder=5)


def architecture() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 7.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Four layers
    box(ax, 8, 78, 58, 14, "用户层｜浏览器 + Streamlit 页面",
        "检索模式 / Top-k / 问题输入 / 回答与来源展开", color="#F2F7FC")
    box(ax, 8, 53, 58, 16, "应用层｜RAG 服务",
        "Prompt 构造 → 调用生成模型 → 引用标注与拒答约束", color="#EAF2FB")
    box(ax, 8, 28, 58, 16, "检索层｜混合检索",
        "BM25 关键词检索  +  bge-m3 语义向量检索  +  RRF 融合", color="#E8F5E9", edge="#54A24B")
    box(ax, 8, 6, 58, 14, "数据层｜D2L 语料与索引",
        "35 页 → 237 个二级小节 → 1,102 块（≤600 字）→ 向量矩阵 + BM25", color="#FFF4E6", edge="#F58518")

    # External API
    box(ax, 73, 53, 22, 16, "硅基流动 API",
        "Qwen2.5-7B-Instruct\nBAAI/bge-m3", color="#F5F0FF", edge="#7E57C2", title_size=12, sub_size=9)

    # Offline pipeline
    box(ax, 70, 6, 25, 14, "离线数据流程",
        "crawl.py → 清洗/切块\nbuild_index.py → 向量索引", color="#F5F5F5", edge="#888888", title_size=11, sub_size=8)

    arrow(ax, 37, 78, 37, 69, "问题 / 模式", rad=0.0)
    arrow(ax, 37, 53, 37, 44, "检索 Top-k")
    arrow(ax, 37, 28, 37, 20, "读取索引")
    arrow(ax, 66, 61, 73, 61, "Chat / Embedding")
    arrow(ax, 73, 57, 66, 57, "回答 / 向量", rad=0.0)
    arrow(ax, 8, 61, 3, 61, "", color="#4C78A8")
    arrow(ax, 3, 61, 3, 85, "回答 + 引用", color="#4C78A8", rad=0.0)
    arrow(ax, 3, 85, 8, 85, "", color="#4C78A8")
    arrow(ax, 66, 11, 70, 11, "", color="#888888")

    ax.set_title("《动手学深度学习》课程答疑助手总体架构", fontsize=15, pad=12)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_architecture.png", dpi=300)
    plt.close(fig)


def workflow() -> None:
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(2, 90, "离线构建", fontsize=13, fontweight="bold", color="#F58518")
    xs = [(2, 85, 18, 12, "crawl.py", "抓取 D2L 页面"),
          (24, 85, 18, 12, "data/raw/*.json", "正文清洗"),
          (46, 85, 18, 12, "build_index.py", "切块 + 向量化"),
          (68, 85, 18, 12, "chunks + embeddings", "BM25 / 向量索引")]
    for x, y, w, h, title, sub in xs:
        box(ax, x, y, w, h, title, sub, color="#FFF4E6", edge="#F58518", title_size=10, sub_size=8)
    for i in range(len(xs) - 1):
        arrow(ax, xs[i][0] + xs[i][2], 91, xs[i + 1][0], 91)

    ax.text(2, 55, "在线问答", fontsize=13, fontweight="bold", color="#4C78A8")
    ys = [(2, 50, 15, 12, "用户问题", "中文自然语言"),
          (21, 50, 15, 12, "查询表示", "分词 / bge-m3"),
          (40, 50, 17, 12, "双路检索", "BM25 + 向量"),
          (61, 50, 14, 12, "RRF 融合", "Top-k 片段"),
          (79, 50, 18, 12, "Prompt + LLM", "Qwen2.5-7B"),
          (79, 26, 18, 12, "回答 + 来源", "引用 / 拒答")]
    for x, y, w, h, title, sub in ys:
        box(ax, x, y, w, h, title, sub, color="#EAF2FB", edge="#4C78A8", title_size=10, sub_size=8)
    for i in range(len(ys) - 2):
        arrow(ax, ys[i][0] + ys[i][2], 56, ys[i + 1][0], 56)
    arrow(ax, 88, 50, 88, 38, "", rad=0.0)
    aa = FancyArrowPatch((88, 38), (88, 50), arrowstyle="-|>", mutation_scale=14, linewidth=1.5, color="#4C78A8")
    ax.add_patch(aa)
    ax.text(90.5, 43, "生成", fontsize=9, color="#4C78A8")

    ax.set_title("离线语料构建与在线问答流程", fontsize=15, pad=12)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_workflow.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    architecture()
    workflow()
    print("diagrams saved")
