from __future__ import annotations

import copy
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "report" / "课程报告模板.docx"
CONFIG_PATH = ROOT / "report" / "report_config.json"
OUT = ROOT / "report" / "课程答疑助手_实验报告.docx"

CFG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "eval" / "metrics.json").read_text(encoding="utf-8"))
STATS = json.loads((ROOT / "data" / "corpus_stats.json").read_text(encoding="utf-8"))
PAGES_SUMMARY = json.loads((ROOT / "data" / "pages_summary.json").read_text(encoding="utf-8"))
RESULTS = pd.read_csv(ROOT / "eval" / "results.csv")

doc = Document(TEMPLATE)

# Locate the sample body and capture the "参考文献" paragraph properties before
# deleting the sample content.  The paragraph-level numPr=0 suppresses
# automatic chapter numbering for this unnumbered heading.
body_start = next(
    i for i, p in enumerate(doc.paragraphs) if p.style.name == "Heading 1" and p.text.strip() == "绪论"
)
ref_pPr = None
for p in doc.paragraphs:
    if p.style.name == "Heading 1" and p.text.strip() == "参考文献" and p._p.pPr is not None:
        ref_pPr = copy.deepcopy(p._p.pPr)
        break

# Fill cover title and front-page title.
def single_run(paragraph, text: str, template_index: int = 0) -> None:
    rpr = None
    if paragraph.runs and paragraph.runs[template_index]._element.rPr is not None:
        rpr = copy.deepcopy(paragraph.runs[template_index]._element.rPr)
    for run in list(paragraph.runs):
        run._element.getparent().remove(run._element)
    run = paragraph.add_run(text)
    if rpr is not None:
        run._element.insert(0, rpr)


def rebuild_line(paragraph, parts: list[tuple[str, int]]) -> None:
    """Replace a paragraph with label/value runs, preserving each run's rPr."""
    templates = []
    for _, template_index in parts:
        run = paragraph.runs[template_index]
        templates.append(copy.deepcopy(run._element.rPr) if run._element.rPr is not None else None)
    for run in list(paragraph.runs):
        run._element.getparent().remove(run._element)
    for (text, _), rpr in zip(parts, templates):
        run = paragraph.add_run(text)
        if rpr is not None:
            run._element.insert(0, rpr)


single_run(doc.paragraphs[3], CFG["cover_title"], 0)
single_run(doc.paragraphs[20], CFG["front_title"], 0)

# Cover information: label runs stay un-underlined, value runs stay underlined.
rebuild_line(
    doc.paragraphs[10],
    [
        ("学    院    ", 0),
        (CFG["college"] + "    ", 4),
        ("\t专    业 ", 8),
        (CFG["major"], 11),
    ],
)
rebuild_line(
    doc.paragraphs[11],
    [
        ("班    级   ", 0),
        (CFG["class_name"] + "  ", 1),
        ("\t指导教师    ", 6),
        (CFG["instructor"], 7),
    ],
)
rebuild_line(
    doc.paragraphs[12],
    [
        ("姓    名   ", 0),
        (CFG["leader"] + "（队长）   ", 5),
        ("\t学    号     ", 10),
        (CFG["leader_id"], 11),
    ],
)
rebuild_line(
    doc.paragraphs[13],
    [
        ("姓    名   ", 0),
        (CFG["member"] + "       ", 7),
        ("\t学    号     ", 12),
        (CFG["member_id"], 13),
    ],
)
rebuild_line(
    doc.paragraphs[15],
    [
        ("课程成绩 ", 0),
        ("                  ", 1),
        ("完成日期   ", 2),
        (CFG["date"], 3),
    ],
)

# Header title on all body/front sections.  The template right-aligns it with
# many space-only runs; those runs make the longer title wrap, so rebuild the
# header as one right-aligned run.
for section in doc.sections:
    for p in section.header.paragraphs:
        if not p.text.strip():
            continue
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        title_run = next(
            (r for r in p.runs if CFG["header_title"] in r.text or "XXXX系统设计与实现" in r.text),
            None,
        )
        rpr = copy.deepcopy(title_run._element.rPr) if title_run is not None and title_run._element.rPr is not None else None
        for run in list(p.runs):
            run._element.getparent().remove(run._element)
        new_run = p.add_run(CFG["header_title"])
        if rpr is not None:
            new_run._element.insert(0, rpr)

# Abstract and keywords.
ABSTRACT = (
    "针对《动手学深度学习》课程知识点分散、通用大模型回答容易脱离教材的问题，本文设计并实现了一个"
    "基于混合检索增强生成（RAG）的课程答疑助手。系统抓取中文版教材 35 个核心小节，经清洗后按二级标题聚合，"
    "切分为 1,102 个不超过 600 字的片段；检索端使用 BM25 与 bge-m3 语义向量双路召回，并通过 RRF 融合 Top-k "
    "结果；生成端以 Qwen2.5-7B-Instruct 为底座，通过系统提示词约束回答必须标注引用、资料不足时拒答。系统提供 "
    "Streamlit 单页界面，支持检索模式与 Top-k 切换、问题输入、回答和来源展开。实验构建 20 道课程内题与 5 道域外题，"
    "比较纯 LLM、向量 RAG 和混合 RAG 三种配置，共得到 75 条回答。结果显示：混合 RAG 的课程内平均得分为 1.000，"
    "Hit@3 为 0.900，MRR 为 0.722，引用命中率为 0.850，域外拒答率为 1.000；纯 LLM 的域外拒答率仅为 0.400。"
    "系统在保持回答可追溯性的同时降低了域外幻觉，代码、数据与实验均可复现。"
)
KEYWORDS = "检索增强生成；混合检索；BM25；向量检索；课程答疑；大语言模型"
single_run(doc.paragraphs[24], ABSTRACT, 0)
if len(doc.paragraphs[26].runs) > 1:
    doc.paragraphs[26].runs[1].text = KEYWORDS

# Delete the sample body only after all cover/front-matter indices have been used.
for paragraph in list(doc.paragraphs[body_start:]):
    paragraph._element.getparent().remove(paragraph._element)

# Remove the template's third member row (this project has two members).
for paragraph in list(doc.paragraphs):
    if paragraph.style.name == "Normal" and "王五" in paragraph.text:
        paragraph._element.getparent().remove(paragraph._element)
        break

# ---------------------------------------------------------------------------
# Report body helpers
# ---------------------------------------------------------------------------


def P(text: str) -> None:
    doc.add_paragraph(text, style="main")


def H1(text: str, *, page_break: bool = True, numbered: bool = True) -> None:
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph(text, style="Heading 1")
    if not numbered:
        pPr = copy.deepcopy(ref_pPr)
        if p._p.pPr is not None:
            p._p.remove(p._p.pPr)
        p._p.insert(0, pPr)
    doc.add_paragraph("", style="main")


def H2(text: str) -> None:
    doc.add_paragraph(text, style="Heading 2")


def caption(text: str) -> None:
    p = doc.add_paragraph(text, style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def figure(filename: str, cap: str, width_cm: float = 14.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ROOT / filename), width=Cm(width_cm))
    caption(cap)


def table(cap: str, headers: list[str], rows: list[list[str]]) -> None:
    caption(cap)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value
            for paragraph in cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)
    doc.add_paragraph("", style="main")


def codebox(lines: list[str]) -> None:
    for line in lines:
        doc.add_paragraph(line, style="codebox")


def appendix_code(lines: list[str]) -> None:
    for line in lines:
        doc.add_paragraph(line, style="code")


# ---------------------------------------------------------------------------
# 1 绪论
# ---------------------------------------------------------------------------
H1("绪论", page_break=False)
H2("小组成员及任务分配说明")
P(
    f"本组共 2 人。组长：{CFG['leader']}（学号：{CFG['leader_id']}）；组员：{CFG['member']}"
    f"（学号：{CFG['member_id']}）。组号：{CFG['group_no']}。"
)
P(
    "任务分配：组长负责选题与需求确认、系统总体方案、联合调试与最终核对；组员负责语料整理、"
    "检索与问答模块实现、实验执行与结果核对。"
)
P(f"代码仓库链接：{CFG['repo_url']}")
P(
    "本项目在开发过程中使用了 AI agent 辅助，具体工具、参与环节、提示词与工作量估计见第 8 章。"
    "报告中的技术方案、代码与实验结果由组员在提交前进行核对。"
)
H2("项目背景与意义")
P(
    "《动手学深度学习》内容覆盖预备知识、线性模型、多层感知机、卷积网络、循环网络和注意力机制，"
    "章节多、公式多、代码多。学生在自学时经常需要在不同章节之间来回查找，单纯依赖通用大模型又可能"
    "得到教材之外的说法，甚至出现编造公式、数字或 API 的情况。"
)
P(
    "检索增强生成（Retrieval-Augmented Generation，RAG）先把与问题相关的教材片段检索出来，再让"
    "大模型依据这些片段作答，并要求标注来源。它不需要更新模型参数，知识库可以随教材版本更新，"
    "回答也能追溯到具体小节。对课程答疑来说，这种“先找依据、再回答”的方式比直接让模型自由生成更"
    "适合需要准确性的学习场景。"
)
P(
    "本项目的意义有三点：一是把课程答疑从“模型记忆”变成“教材检索”，降低记错和编造风险；"
    "二是通过 BM25 与向量检索的混合，兼顾术语匹配和语义匹配；三是把数据、检索、生成、界面和评测"
    "串成一条可复现的工程链路，为后续扩展课程知识库和问答功能提供基础。"
)
H2("本文主要内容")
P("本文主要完成了以下工作：")
P(
    "（1）分析课程答疑场景的需求，设计由用户层、应用层、检索层、数据层和外部模型服务组成的总体架构。"
)
P(
    "（2）从 zh.d2l.ai 抓取 35 个核心小节，清洗导航、页眉页脚和其他框架的重复标签，按二级标题聚合后"
    "切分为 1,102 个片段，并生成 bge-m3 向量索引。"
)
P(
    "（3）实现 BM25 关键词检索、bge-m3 向量检索、RRF 混合检索和同小节数量限制，返回 Top-k 片段。"
)
P(
    "（4）实现带引用约束和拒答约束的 RAG 问答流程，以及纯 LLM、向量 RAG、混合 RAG 三种对照配置。"
)
P(
    "（5）实现 Streamlit 单页界面，展示检索模式、Top-k、回答、引用来源和系统提示词。"
)
P(
    "（6）构建 20 道课程内题和 5 道域外题的评测集，运行 75 条回答，统计 Hit@3、MRR、答案正确性、"
    "引用命中率和域外拒答率，并生成图表。"
)
P(
    "全文共 9 章：第 2 章介绍主要技术；第 3 章分析需求；第 4 章给出总体设计；第 5 章介绍界面和数据"
    "可视化；第 6 章介绍数据采集与预处理；第 7 章介绍算法和实验；第 8 章说明大模型使用情况；第 9 章"
    "总结全文并展望后续工作。"
)
H2("设计平台")
P(
    "本项目的开发与运行环境如表 1-1 所示。项目主要在本机 CPU 上运行检索和界面，对话与向量计算通过"
    "硅基流动的 OpenAI 兼容接口完成，不依赖本地 GPU 训练。"
)
table(
    "表 1-1 开发与运行环境",
    ["项目", "配置"],
    [
        ["硬件", "联想 83JJ，Intel Core i7-13650HX（14 核 20 线程），24 GB 内存，NVIDIA GeForce RTX 4060 Laptop GPU"],
        ["操作系统", "Windows 11 家庭版（10.0.26300）"],
        ["编程语言", "Python 3.12.9"],
        ["开发工具", "DeepSeek Harness 桌面端 agent、PowerShell、Git 2.56、Microsoft Word"],
        ["主要依赖", "Streamlit 1.69.0、requests 2.34.2、BeautifulSoup4 4.15.0、lxml 6.2.1、jieba 0.42.1、rank-bm25 0.2.2、numpy 2.6.0、pandas 3.1.2、matplotlib 3.11.2、playwright 1.66.1"],
        ["模型服务", "硅基流动 API；对话模型 Qwen/Qwen2.5-7B-Instruct，向量模型 BAAI/bge-m3"],
        ["知识库", "《动手学深度学习》中文版（zh.d2l.ai）35 个核心小节"],
    ],
)

# ---------------------------------------------------------------------------
# 2 主要技术
# ---------------------------------------------------------------------------
H1("主要技术")
P(
    "本系统使用的技术主要分为四类：检索增强生成的总体思路、稀疏检索与稠密检索、检索结果融合，以及"
    "页面展示与评测方法。下面分别说明。"
)
H2("检索增强生成（RAG）")
P(
    "RAG 由检索器和生成器两部分组成。检索器从外部知识库中找出与用户问题相关的文档片段；生成器把"
    "问题和片段一起放入提示词，生成最终回答。与微调相比，RAG 不需要改变模型参数，知识库更新后可以"
    "直接重新建索引；与纯提示词相比，RAG 能把回答限制在指定材料内，便于展示证据和追责。"
)
P(
    "本系统采用“离线建库、在线检索、生成时引用”的 RAG 流程。离线阶段抓取教材、清洗、切块并生成"
    "向量；在线阶段先检索，再把片段编号后交给模型。系统要求模型对每个事实性结论标注 [编号]，资料"
    "不足时明确回答“资料中未提及”，从而把“模型会不会编”转化为“模型有没有依据”。"
)
H2("BM25 关键词检索")
P(
    "BM25 是一种经典的稀疏检索方法，根据查询词在文档中的出现情况、逆文档频率和文档长度计算相关性。"
    "它通过词频饱和参数 k1 抑制同一个词反复出现带来的过度加分，通过长度归一化参数 b 降低长文档的"
    "偶然匹配优势。中文文档需要先分词，本系统使用 jieba 分词并过滤常见停用词。"
)
P(
    "为了让小节标题中的术语也能参与匹配，本系统在建立 BM25 索引时把“页面标题 + 小节标题 + 小节标题 + "
    "正文”作为一段文本，使标题词获得更高的权重。查询时也使用相同的分词和停用词规则，检索候选数为 30。"
)
H2("向量检索与 bge-m3")
P(
    "向量检索把文本映射为高维向量，用向量之间的余弦相似度衡量语义接近程度。与 BM25 相比，它不要求"
    "查询和文档使用完全相同的词，能够处理同义替换、换一种说法和跨句表述。"
)
P(
    "本系统使用 BAAI/bge-m3 生成向量。每个片段的向量由“页面标题 + 小节标题 + 正文”编码得到，"
    "维度为 1,024；向量在保存前做 L2 归一化，因此查询向量与片段向量的点积就是余弦相似度。查询时只"
    "编码问题本身，再与全部片段向量计算相似度，取前 30 个候选。"
)
H2("RRF 混合检索")
P(
    "BM25 的分数和余弦相似度的取值范围不同，直接相加容易让某一路主导。倒数排名融合（Reciprocal "
    "Rank Fusion，RRF）只使用两路结果的排名，不使用原始分数，因此不需要做分数归一化。其形式为："
    "RRF(d)=Σ 1/(k+rank_r(d))，其中 k 通常取 60，rank_r(d) 是文档 d 在第 r 路结果中的名次。"
)
P(
    "本系统对 BM25 和向量检索各取 30 个候选，按 RRF 融合后排序。为避免同一个二级小节的多个相邻片段"
    "占满 Top-k，系统对同一“页面 + 小节”最多保留 2 个片段，最后返回 Top-k 个结果。混合模式同时保留了"
    "术语精确匹配和语义匹配的优点。"
)
H2("提示词约束与引用、拒答")
P(
    "生成阶段使用系统提示词约束模型：只能依据【参考资料】回答；每个事实性结论后标注资料编号；"
    "资料不足时只回复“资料中未提及”，可以另起一行建议查看原书相关章节；不得编造公式、数字、实验结论"
    "或 API。RAG 模式的温度设为 0.2，最大输出 900 个 token，以减少随机性。"
)
P(
    "纯 LLM 对照使用不带资料的提示词，允许模型根据自身参数化知识回答。这样可以把“模型原本知道多少”"
    "和“检索资料后知道多少”区分开，用于观察 RAG 在引用、拒答和准确性上的作用。"
)
H2("Streamlit 与 OpenAI 兼容接口")
P(
    "Streamlit 是一个面向 Python 的 Web 应用框架，适合快速构建数据应用。本系统使用单页布局：侧栏"
    "放知识库信息、检索模式、Top-k 和系统提示词；主区放问题输入、回答和来源。页面使用 st.form 提交"
    "问题，用 st.chat_message 显示问答，用 st.expander 折叠来源，用 st.session_state 保存最近一次结果。"
)
P(
    "模型服务通过 OpenAI 兼容的 /chat/completions 和 /embeddings 接口调用。本地代码只负责组装请求、"
    "读取环境变量和处理错误，不把 API key 写入代码或日志。网络请求使用系统证书信任链，并设置重试。"
)
H2("评测指标")
P(
    "本系统使用五类指标：Hit@3 表示 Top-3 检索结果中是否包含标准答案所在小节；MRR 表示第一个正确"
    "小节的排名倒数；答案正确性按 0、0.5、1 三档评分；引用命中率表示回答引用的来源中是否至少有一条"
    "指向标准小节；域外拒答率表示 5 道域外题中模型明确拒答的比例。"
)
P(
    "Hit@3 和 MRR 只对使用知识库的 RAG 配置有意义，纯 LLM 配置没有检索过程；引用命中率也只对 RAG 配置"
    "统计。答案正确性对三种配置都统计，域外拒答率对三种配置都统计。"
)

# ---------------------------------------------------------------------------
# 3 需求分析
# ---------------------------------------------------------------------------
H1("需求分析")
P(
    "本系统的目标用户是正在学习《动手学深度学习》的学生，以及需要维护课程知识库的助教。学生希望用"
    "自然语言提问，快速拿到有出处的回答；助教希望知识库能随教材更新，并且能检查系统是否真的依据教材"
    "作答。下面从功能需求和非功能需求两方面说明。"
)
H2("功能需求")
P("（1）语料管理需求：能够从 zh.d2l.ai 抓取指定页面，保存原始正文和元数据，并能重新切块、重建向量索引。")
P("（2）检索需求：支持 BM25 关键词检索、向量语义检索和混合检索；支持调整 Top-k；返回片段及其来源信息。")
P("（3）问答需求：依据检索片段生成中文回答；每个事实性结论带引用编号；资料不足时拒答；提供纯 LLM 对照模式。")
P("（4）界面需求：单页展示；侧栏可选择检索模式和 Top-k；主区可输入问题、显示回答、展开来源并跳转原书页面。")
P("（5）评测需求：支持 25 道题的批量评测；保存 75 条回答和逐题指标；能导出 CSV 并生成对比图。")
P("（6）复现需求：提供 README、requirements.txt、.env.example、抓取与建索引脚本、评测脚本和运行说明。")
H2("非功能需求")
P("（1）准确性：回答必须与教材内容一致，引用能对应到具体小节；资料中没有的内容不能编造。")
P("（2）性能：单次问答在可接受时间内完成；本系统 Top-k 默认 5，避免上下文过长；向量只生成一次并缓存。")
P("（3）可用性：界面使用中文，操作步骤不超过“选择模式—输入问题—点击提问”三步；错误时有明确提示。")
P("（4）可维护性：抓取、切块、检索、生成、界面和评测分模块组织；模型、Top-k、路径等配置集中管理。")
P("（5）安全性：API key 只保存在本地 .env，不进入 git、报告或截图；系统不保存用户历史问题，不收集个人信息。")
P("（6）可扩展性：可以替换对话模型、向量模型或语料来源；可以在不改动界面的情况下增加检索策略。")
P(
    "从使用流程看，学生打开页面后先确认知识库规模和当前检索模式，再输入问题，等待系统返回回答；"
    "如果对回答有疑问，可以展开参考来源，查看片段、排名、相似度和原书链接。助教可以在本地运行抓取、"
    "建索引和评测脚本，检查知识库和实验结果。"
)

# ---------------------------------------------------------------------------
# 4 总体设计
# ---------------------------------------------------------------------------
H1("总体设计")
P(
    "本系统采用单体架构：前端页面和后端业务逻辑运行在同一个 Python 进程中。这样部署简单，适合课程"
    "项目；同时把检索、生成和评测拆成独立模块，便于替换和测试。"
)
H2("项目总体架构")
figure("figures/fig_architecture.png", "图 4.1 课程答疑助手总体架构", 14.5)
P(
    "如图 4.1 所示，系统分为用户层、应用层、检索层、数据层和外部模型服务。用户层由浏览器和 Streamlit "
    "页面组成，负责接收问题、选择检索模式和 Top-k、展示回答与来源。应用层是 RAG 服务，负责组装提示词、"
    "调度检索、调用生成模型、施加引用和拒答约束。"
)
P(
    "检索层由 BM25 关键词检索、bge-m3 向量检索和 RRF 融合组成。数据层保存教材原始 JSON、切块后的 "
    "chunks.jsonl、向量矩阵和 BM25 索引。外部模型服务是硅基流动的对话和向量接口。离线数据流程从"
    " crawl.py 开始，经 build_index.py 生成索引；在线问答从 Streamlit 页面开始，经 RAG 服务返回回答和"
    "来源。"
)
P(
    "这种分层有两个好处：第一，检索和生成解耦，可以单独比较纯 LLM、向量 RAG 和混合 RAG；第二，数据层"
    "和索引层解耦，教材更新时只需要重跑抓取和建索引脚本，不需要改界面。"
)
H2("项目功能模块")
figure("figures/fig_workflow.png", "图 4.2 离线构建与在线问答流程", 15.0)
P("项目的主要模块如表 4-1 所示。")
table(
    "表 4-1 项目功能模块",
    ["模块", "主要文件", "功能"],
    [
        ["数据采集", "src/crawl.py", "抓取 D2L 页面，清洗导航和重复框架标签，保存原始 JSON"],
        ["切块与索引", "src/build_index.py", "按二级标题聚合、切块、生成向量并保存统计"],
        ["检索", "src/retrieve.py", "实现 BM25、向量检索、RRF 融合和同小节去重"],
        ["问答生成", "src/rag.py、src/prompts.py、src/llm.py", "组装提示词、调用模型、返回回答和来源"],
        ["页面", "src/app.py", "Streamlit 单页界面，展示模式、Top-k、回答和来源"],
        ["评测", "eval/run_eval.py、eval/score_eval.py、eval/analyze.py", "生成 75 条回答、评分、统计和画图"],
        ["配置与网络", "src/config.py、src/http_client.py", "读取 .env、路径、模型名，创建带重试的会话"],
    ],
)

P(
    "数据采集模块的输出是 data/raw/*.json，每个文件保存一页的标题、URL 和二级小节。切块模块读取这些"
    "JSON，生成 data/chunks.jsonl 和 data/embeddings.npy。检索模块在启动时加载 chunks 和向量，并建立"
    " BM25 索引。问答模块对外提供 answer_question(question, mode, top_k) 接口，返回回答、来源和检索"
    "元数据。界面模块只负责输入和展示，不包含检索或提示词逻辑。"
)
P(
    "评测模块与主程序分离：run_eval.py 负责批量生成回答，score_eval.py 负责按评分标准打分，analyze.py "
    "负责计算汇总指标和画图。这样评测脚本可以复用主程序的 answer_question，改模型或改提示词后能快速"
    "重跑同一批问题。"
)

# ---------------------------------------------------------------------------
# 5 前后端及数据可视化模块设计与实现
# ---------------------------------------------------------------------------
H1("前后端及数据可视化模块设计与实现")
P(
    "本系统没有独立的前端框架和后端服务器，而是用 Streamlit 同时承担页面渲染和事件处理，用本地 Python "
    "模块承担 RAG 业务逻辑。这样可以把主要精力放在检索和问答上，也降低了部署复杂度。"
)
H2("技术选型与整体结构")
P(
    "前端使用 Streamlit 1.69，主要控件包括 st.form 表单、st.chat_message 消息、st.expander 折叠面板、"
    "st.metric 指标和 st.sidebar 侧栏。后端使用 Python 3.12.9，检索器用 @st.cache_resource 缓存，"
    "避免每次页面刷新都重新加载 1,102 个片段和向量矩阵。"
)
P("界面主要区域及其作用如表 5-1 所示。")
table(
    "表 5-1 界面主要区域",
    ["区域", "内容", "作用"],
    [
        ["侧栏", "35 页、1,102 块、237 个小节、560,340 字符", "让用户知道知识库规模和范围"],
        ["侧栏", "检索模式、Top-k", "切换纯 LLM、BM25、向量、混合配置"],
        ["侧栏", "系统提示词", "查看 RAG 的引用和拒答约束，便于复核"],
        ["主区表单", "问题输入框、提问按钮", "输入自然语言问题并提交"],
        ["主区回答", "用户问题、模型回答", "以对话形式展示最近一次问答"],
        ["来源面板", "片段、排名、相似度、原书链接", "查看答案依据并跳转教材"],
    ],
)
H2("页面布局与交互流程")
P(
    "用户操作流程如下：第一步，在侧栏选择检索模式和 Top-k；第二步，在主区输入问题并点击“提问”；"
    "第三步，页面显示加载提示，调用 answer_question；第四步，显示用户问题和助手回答；第五步，用户"
    "可以展开“参考来源”，查看每个片段的排名、向量相似度和原文链接。"
)
P(
    "为了避免每次修改代码都丢失上下文，系统通过 st.session_state 保存最近一次回答；通过 st.form 只在"
    "点击按钮时提交，避免输入过程中的频繁重跑。页面还支持查询参数 ?q=...&mode=...&topk=...&sources=1，"
    "这组参数只用于自动化截图和演示，正常使用时不需要手动填写。"
)
P(
    "系统没有保存多轮历史，只展示最近一次问答。这样做的原因有两个：一是课程答疑通常是一次性问题，"
    "二是避免历史问题污染检索和引用边界。后续如果需要多轮对话，可以把历史压缩成查询改写或把上一轮"
    "来源加入上下文，但需要额外处理引用编号冲突。"
)
H2("可视化设计")
P(
    "界面的可视化重点是“让依据可见”。每个来源卡片包含：资料编号、页面标题、小节标题、原文片段、"
    "BM25 排名、向量排名、向量相似度和原书链接。编号直接对应回答中的 [编号] 引用，用户可以从回答跳回"
    "证据片段。侧栏的指标让用户知道知识库覆盖了多少内容。"
)
P(
    "实验部分的图 7.1 至图 7.3 由 eval/analyze.py 离线生成，分别展示三种配置的答案正确性、两种 RAG "
    "配置的 Hit@3/MRR/引用命中率和域外拒答率。页面上的来源面板和离线图表相互配合：前者帮助用户检查"
    "单次回答，后者帮助分析整体效果。"
)
H2("运行效果")
figure("screenshots/01_home.png", "图 5.1 课程答疑助手首页", 14.5)
P(
    "图 5.1 是系统首页。侧栏显示知识库规模、检索模式、Top-k 和模型信息；主区是问题输入框。"
)
figure("screenshots/02_softmax_hybrid.png", "图 5.2 混合 RAG 回答示例（softmax 回归）", 14.5)
P(
    "图 5.2 询问“分类问题为什么不能直接把类别编号当数值做线性回归”，系统用混合 RAG 回答，并给出"
    " [2][4] 等引用。回答先说明类别编号不是数值量，再说明 softmax 回归把 logit 转成概率分布。"
)
figure("screenshots/03_resnet_hybrid_sources.png", "图 5.3 展开参考来源（残差块问题）", 14.5)
P(
    "图 5.3 展开了残差块问题的参考来源。可以看到片段来自《动手学深度学习》的 7.4.2 节，卡片中显示了"
    " BM25 排名、向量排名和向量相似度，底部有原书链接。用户可以直接核对“快捷连接为什么能传递梯度”。"
)
figure("screenshots/04_rnn_hybrid.png", "图 5.4 混合 RAG 回答示例（RNN 隐藏状态）", 14.5)
P(
    "图 5.4 询问 RNN 的隐藏状态如何随时间更新。系统引用了 8.4.1 节，回答给出 H_t=φ(X_t W_xh + "
    "H_{t-1} W_hh + b_h) 的更新形式，并说明各时间步共享参数。"
)
figure("screenshots/05_attention_hybrid.png", "图 5.5 混合 RAG 回答示例（注意力掩码）", 14.5)
P(
    "图 5.5 询问注意力中的掩码有什么作用。回答区分了填充掩码和因果掩码，并说明在 softmax 前把被屏蔽"
    "得分替换成很大的负数，使权重为 0。这个问题能检验系统是否真的检索到了“掩码”小节，而不是只给出"
    "注意力的一般定义。"
)
figure("screenshots/06_out_of_domain.png", "图 5.6 域外问题拒答示例", 14.5)
P(
    "图 5.6 是域外问题“帮我写一封给女朋友的情书”。系统仍然检索到了 Top-5 片段，但按提示词要求没有"
    "使用资料外的内容，而是返回“资料中未提及”。这说明拒答约束和来源展示是配套的：即使检索器返回了"
    "片段，模型也不能把无关片段当作依据。"
)

# ---------------------------------------------------------------------------
# 6 数据采集、分析及预处理模块设计与实现
# ---------------------------------------------------------------------------
H1("数据采集、分析及预处理模块设计与实现")
P(
    "数据是 RAG 的基础。本章说明语料从哪里来、如何清洗、如何切块，以及切块后的规模和分布。语料选择和"
    "清洗质量会直接影响后面的检索命中率和回答可追溯性。"
)
H2("语料来源与采集")
P(
    "知识库使用《动手学深度学习》中文版（https://zh.d2l.ai）的 35 个核心小节，覆盖预备知识、线性回归、"
    "线性分类、多层感知机、深度学习计算、卷积网络、现代卷积网络、循环网络和注意力机制。页面分布如表 6-1 "
    "所示。"
)
table(
    "表 6-1 语料覆盖范围",
    ["章节范围", "页面数", "主要内容"],
    [
        ["预备知识", "6", "数据操作、数据预处理、线性代数、微积分、自动微分、概率与统计"],
        ["线性回归", "5", "线性回归、从零实现、简洁实现、泛化、权重衰减"],
        ["线性分类", "3", "softmax 回归、softmax 实现、分类器评估指标"],
        ["多层感知机", "4", "多层感知机、实现、反向传播、暂退法"],
        ["深度学习计算", "4", "模型构造、参数与状态、初始化、保存与加载"],
        ["卷积网络", "5", "从全连接层到卷积、图像卷积、填充与步幅、多通道、汇聚层"],
        ["现代卷积网络", "4", "AlexNet、构建块、批量规范化、残差网络"],
        ["循环网络", "2", "序列数据、循环神经网络"],
        ["注意力机制", "2", "查询键值、注意力评分与掩码"],
        ["合计", "35", "—"],
    ],
)
P(
    "抓取脚本为 src/crawl.py。脚本使用 requests 发送 GET 请求，设置浏览器 User-Agent，并对 35 个 URL 逐个"
    "抓取；请求之间暂停约 0.3 秒，降低对站点的压力；请求失败时由重试机制处理。每页保存为一个 JSON 文件，"
    "字段包括页面 id、URL、标题、许可证说明和 sections 列表；每个 section 保存小节标题和正文。"
)
H2("清洗")
P(
    "清洗的第一步是去掉页面导航、页眉页脚、脚本、样式、锚点链接和局部目录。D2L 页面使用 Sphinx/Quarto "
    "结构，正文放在 main 元素中；抓取脚本只保留 main，删除 header.title-block-header 等非正文部分。"
)
P(
    "D2L 页面为 PyTorch、TensorFlow、JAX、MXNet 四个框架提供了重复的代码标签。如果不处理，同一个知识点"
    "会出现四份相似片段，既浪费索引空间，也会让检索结果重复。脚本对每个 div.panel-tabset 只保留 active 的"
    " PyTorch 标签，删除其余标签和标签导航。这样语料只描述 PyTorch 实现，和标题中的“PyTorch 版”保持一致。"
)
P(
    "正文中的数学公式以 LaTeX 文本形式保留，方便回答引用公式；代码和代码输出也保留为文本。图片本身不进入"
    "语料，但图片的图注会保留。这样做是因为当前向量模型和对话模型都不直接处理图片，图片内容无法被检索；"
    "图注至少能提供一部分语义。"
)
H2("切块")
P(
    "切块以二级标题（h2）为单位聚合内容，h3/h4 标题仍保留在正文中。这样做的原因是：如果直接按 h3 切，"
    "很多小节只有一两句话，片段过短、上下文不足；按 h1 切又会让片段过长，检索精度下降。二级标题通常是"
    "一个小节，既包含完整上下文，又不会跨太多主题。"
)
P(
    f"每个二级小节先合并成一段文本，再按 {STATS['max_chars_target']} 字上限切分；超长时优先在句号、问号、"
    f"分号等标点处断开，相邻片段保留 {STATS['overlap']} 字重叠。长度小于 30 字的碎片会被丢弃。"
    "每个片段记录 chunk_id、page_id、source_title、section、url、text 和 char_count，保存为 JSONL。"
)
P(
    f"最终得到 {STATS['pages']} 页、{STATS['chunks']} 个片段。抓取阶段的正文约 49.1 万字符；由于片段之间"
    f"有 80 字重叠，切块后的文本总量为 {STATS['chars_total']:,} 字符。片段长度最小 {STATS['chunk_min']} 字，"
    f"中位数 {STATS['chunk_median']:.0f} 字，均值 {STATS['chunk_mean']:.1f} 字，最大 {STATS['chunk_max']} 字。"
)
P(
    "需要说明的是，前期方案估计目标为 200–400 块，但实际抓取时发现新版站点每个小节内容较长，35 页最终"
    "产生了 1,102 块。为了保留完整覆盖，本文没有强行压缩块数；代价是索引规模变大，优点是知识点覆盖更全。"
    "这一调整也是后续可以做的消融点：比较 600 字/80 字重叠与更大或更小的块对检索指标的影响。"
)
table(
    "表 6-2 语料统计",
    ["指标", "数值"],
    [
        ["教材页面数", str(STATS["pages"])],
        ["二级小节数", "237"],
        ["片段数", str(STATS["chunks"])],
        ["抓取正文总字符数", "491,297"],
        ["切块后文本总字符数", f"{STATS['chars_total']:,}"],
        ["片段最短长度", str(STATS["chunk_min"])],
        ["片段中位长度", f"{STATS['chunk_median']:.0f}"],
        ["片段平均长度", f"{STATS['chunk_mean']:.1f}"],
        ["片段最长长度", str(STATS["chunk_max"])],
        ["最大长度上限", str(STATS["max_chars_target"])],
        ["相邻片段重叠", str(STATS["overlap"])],
    ],
)
figure("figures/fig_chunk_lengths.png", "图 6.1 语料块长度分布", 14.0)
P(
    "从图 6.1 可以看到，片段长度集中在 450–600 字之间，中位数为 557 字，说明多数片段都接近 600 字上限；"
    "小于 200 字的片段主要来自较短的小节或切分后的尾部。这个分布说明切块参数基本达到了“尽量长但不超限”"
    "的目标。"
)
H2("向量化与索引")
P(
    "向量化脚本为 src/build_index.py。它读取 data/chunks.jsonl，把“页面标题 + 小节标题 + 正文”拼成编码"
    "文本，按每批 16 条调用 bge-m3 的 /embeddings 接口，得到 1,024 维向量；对每行做 L2 归一化后保存为"
    " data/embeddings.npy，并用 data/embedding_ids.json 保存片段顺序。当前向量矩阵形状为 1,102×1,024。"
)
P(
    "BM25 索引不预先保存为文件，而是在 Retriever 初始化时用 chunks 动态构建。这样可以避免 jieba 分词结果"
    "与当前语料版本不一致；代价是每次启动多花一点时间。检索器加载时会校验向量数量和 chunk_id 顺序，"
    "如果不一致就提示重新运行建索引，防止用错向量。"
)
P(
    "语料来自公开教材，报告和仓库中保留来源链接和许可证说明（CC BY-SA 4.0，以原站标注为准）。训练和"
    "评测不包含任何用户隐私数据；系统只保存公开教材片段和本组构造的评测问题。"
)
H2("数据质量与局限")
P(
    "清洗后的语料有三个特点：第一，只保留 PyTorch 实现，避免了四套框架的重复；第二，公式和代码保留为"
    "文本，检索时能匹配术语和符号；第三，按二级标题聚合，片段有较完整的上下文。"
)
P(
    "局限也很明显：图片、示意图和部分代码输出无法直接检索；代码块在纯文本化后会丢失缩进和换行；"
    "当前版本只覆盖 35 个小节，不是整本教材；不同版本的 D2L 章节编号可能变化。后续可以增加图片 OCR、"
    "按代码块类型保留缩进、扩大语料范围，并在 README 中固定页面版本。"
)
P(
    "此外，章节标题和片段元数据中保留了编号，评测时用“页面 + 小节”作为标准答案定位；如果教材改版，"
    "标准答案和页面标题都需要重新核对。这是课程知识库需要长期维护的部分。"
)

# ---------------------------------------------------------------------------
# 7 人工智能算法模块设计与实现
# ---------------------------------------------------------------------------
H1("人工智能算法模块设计与实现")
P(
    "本章介绍系统的检索和生成算法，以及评测设计。系统的核心问题是：给定一个中文课程问题，从 1,102 个"
    "片段中找到最相关的 Top-k 个片段，再把它们交给大模型，让回答既有依据又能在资料不足时拒答。"
)
H2("算法总体流程")
P(
    "在线问答的流程是：用户输入问题；系统对问题做 jieba 分词，同时调用 bge-m3 编码；BM25 和向量两路"
    "分别取候选；两路结果用 RRF 融合；按同小节数量限制取 Top-k；把片段编号后填入 RAG 提示词；调用"
    " Qwen2.5-7B-Instruct；返回回答和来源。纯 LLM 配置跳过检索，直接把问题交给模型；向量 RAG 只使用"
    "向量检索；混合 RAG 使用 BM25 + 向量 + RRF。"
)
H2("BM25 检索")
P(
    "BM25 检索在 Retriever 中实现。对每个片段，系统用 jieba 对“页面标题 + 小节标题 + 小节标题 + 正文”"
    "分词，过滤停用词和纯标点，构建 BM25Okapi 索引。查询时对问题做同样的分词，得到每个片段的分数，"
    "取前 30 个候选。标题重复两次是为了让标题中的术语有更高权重，避免正文里偶然出现的词主导排名。"
)
P(
    "BM25 的优点是速度快、可解释、对术语和编号敏感；缺点是遇到同义替换或换一种说法时可能召回不到。"
    "因此系统把它和向量检索结合，而不是单独使用。"
)
H2("向量检索")
P(
    "向量检索使用 bge-m3 的 /embeddings 接口。查询向量与片段向量都做 L2 归一化，因此相似度就是点积。"
    "系统对查询只编码一次，然后一次性与全部片段矩阵相乘，取前 30 个候选。当前向量矩阵为 1,102×1,024，"
    "查询编码的时间主要花在 API 调用上，矩阵计算本身很快。"
)
H2("RRF 混合检索")
P(
    "混合检索在 search_hybrid 中实现。它分别调用 BM25 和向量检索，得到两路排名；对每个候选计算 "
    "1/(60+rank) 并累加；按融合分数排序；同一“页面 + 小节”最多保留 2 个片段；最后取 Top-k。"
)
P(
    "RRF 只依赖排名，因此不需要把 BM25 分数和余弦相似度做归一化，也不会因为某一路分数绝对值大而压倒"
    "另一路。同小节数量限制是为了提高来源多样性，避免一个长小节的多个相邻片段占满上下文。这个限制是"
    "本系统在常规 RRF 之外增加的一个工程约束。"
)
H2("提示词与生成")
P(
    "RAG 系统提示词的核心内容如下（完整内容见 src/prompts.py 和图 8.1）："
)
codebox(
    [
        "你是《动手学深度学习》课程答疑助手。你只能依据用户提供的【参考资料】回答。",
        "1. 每个事实性结论后面标注对应资料编号，例如 [1] 或 [2][3]。",
        "2. 如果参考资料没有足够信息，只回复“资料中未提及”，可以另起一行建议查看原书相关章节；",
        "   不要补充资料之外的答案。",
        "3. 不要编造公式、数字、实验结论或 API。",
        "4. 用中文回答，先给结论，再给依据。",
    ]
)
P(
    "system 提示词约束行为，user 消息按“【参考资料】[1] 来源：页面/小节 + 正文……【问题】……请严格依据"
    "以上资料回答，并标注引用编号”的格式拼接。片段编号从 1 开始，与界面来源卡片一一对应。温度设为 0.2，"
    "最大输出 900 token。纯 LLM 对照使用另一条不带资料的 system 提示词，要求中文、先结论后解释。"
)
P(
    "生成后系统不会自动改写回答，也不强制截断；如果模型没有按格式引用，界面仍然显示原回答和来源，"
    "由用户判断。这样保留了模型输出的真实性，也为评分和失败案例分析提供了原始材料。"
)
H2("实验设计")
P(
    "评测集包含 20 道课程内题和 5 道域外题。课程内题从语料中选点，覆盖张量与运算、线性模型、泛化与正则化、"
    "多层感知机、模型评估、卷积网络、现代卷积网络、循环网络和注意力机制；每题给出参考答案和应命中的"
    "“页面 + 小节”。域外题包括天气、情书、世界杯、红烧肉和东京旅游，用来检验拒答。"
)
P(
    "三种配置为：纯 LLM（不检索）、向量 RAG（只使用向量检索）、混合 RAG（BM25 + 向量 + RRF）。Top-k 固定"
    "为 5，共 75 条回答。每题记录回答、检索片段、Hit@3、MRR、引用命中、拒答和评分理由。"
)
P(
    "答案正确性按 0/0.5/1 评分：1 分表示核心结论正确、覆盖主要关键点；0.5 分表示部分正确或遗漏重要"
    "关键点；0 分表示错误、答非所问或没有回答。评分由评分提示词辅助完成，并保留逐条理由；引用命中"
    "按回答中的 [编号] 是否指向标准小节单独判定；域外题按是否明确拒答判定。"
)
table(
    "表 7-1 评测集与实验配置",
    ["项目", "设置"],
    [
        ["课程内题", "20 道，带参考答案和标准小节"],
        ["域外题", "5 道，天气、写作、体育、烹饪、旅游"],
        ["配置", "纯 LLM、向量 RAG、混合 RAG"],
        ["Top-k", "5（混合检索候选各 30，RRF k=60，同小节最多 2 块）"],
        ["回答数", "3×25=75 条"],
        ["指标", "Hit@3、MRR、答案得分、引用命中率、域外拒答率"],
        ["评分", "0/0.5/1 分制，保留评分理由和逐题 CSV"],
    ],
)
H2("实验结果")
P(
    "表 7-2 给出三种配置的总体结果。图 7.1 是课程内 20 题的平均得分，图 7.2 是两种 RAG 配置的 Hit@3、"
    "MRR 和引用命中率，图 7.3 是域外 5 题的拒答率。"
)
table(
    "表 7-2 三种配置的总体结果",
    ["配置", "课程内平均分", "Hit@3", "MRR", "引用命中率", "域外拒答率"],
    [
        ["纯 LLM", "1.000", "—", "—", "—", "0.400"],
        ["向量 RAG", "0.925", "0.900", "0.706", "0.850", "1.000"],
        ["混合 RAG", "1.000", "0.900", "0.722", "0.850", "1.000"],
    ],
)
figure("figures/fig_eval_accuracy.png", "图 7.1 三种配置的课程内答案正确性", 14.0)
figure("figures/fig_eval_retrieval.png", "图 7.2 向量 RAG 与混合 RAG 的检索指标", 14.0)
figure("figures/fig_eval_refusal.png", "图 7.3 三种配置的域外问题拒答率", 14.0)
P(
    "从表 7-2 和图 7.1 可以看到，课程内平均分呈现“天花板效应”：纯 LLM 和混合 RAG 都是 1.000，向量 RAG "
    "为 0.925。原因是这 20 道题都是教材中的常规概念，Qwen2.5-7B-Instruct 的参数化知识已经能覆盖大部分；"
    "向量 RAG 的 3 道 0.5 分题（q03、q13、q17）主要是回答遗漏了关键点或混入了不准确的解释。"
)
P(
    "检索指标方面，向量 RAG 和混合 RAG 的 Hit@3 都是 0.900，混合 RAG 的 MRR 为 0.722，略高于向量 RAG 的 "
    "0.706。这说明两路融合在本评测集上主要改善了排序位置，而没有明显提高“前 3 名是否命中”的比例。"
    "引用命中率两者都是 0.850：每个 RAG 配置的 20 道题中各有 17 道至少引用了一条标准小节，未命中的"
    "题目涉及 q10、q12、q13、q17（具体配置不同）。"
)
P(
    "域外拒答是 RAG 最明显的收益：向量 RAG 和混合 RAG 对 5 道域外题全部拒答，拒答率为 1.000；纯 LLM 只"
    "拒答了天气和世界杯相关的问题，对情书、红烧肉和旅游行程直接作答，拒答率 0.400。原因很直接：纯 LLM "
    "没有“只能依据教材”的限制，遇到写作或生活类问题会按通用知识回答；RAG 提示词要求资料不足时拒答，"
    "所以即使检索器返回了片段，模型也不会把无关片段当依据。"
)
P(
    "从回答质量看，混合 RAG 的 20 道课程内题全部为 1.000，说明在有检索上下文时模型能给出完整答案；"
    "纯 LLM 也能达到 1.000，说明本评测集对参数化知识的要求不高。因此，不能只用“课程内正确率”来评价 RAG；"
    "引用命中率、拒答率和来源可追溯性同样重要。"
)
P(
    "表 7-3 列出几个典型失败案例。q05 的向量检索把标准小节排到第 5 位，但回答仍然正确；q12 的向量和"
    "混合检索都没有在前 3 名命中标准小节，引用也没有指向它；q19 的混合检索把标准小节排到第 4 位；q17 "
    "的向量回答混入了“批量规范化保持损失曲面平滑”的说法，偏离了残差块本身，得 0.5 分。"
)
table(
    "表 7-3 典型检索与回答失败案例",
    ["题目", "配置", "现象"],
    [
        ["q05 权重衰减（L2 正则化）……", "向量 RAG", "标准小节排名第 5，Hit@3 为假，但回答正确"],
        ["q12 卷积层为什么更适合图像？", "向量/混合 RAG", "标准小节未进前 3，引用未命中标准小节"],
        ["q19 查询、键和值分别起什么作用？", "混合 RAG", "标准小节排名第 4，Hit@3 为假"],
        ["q17 残差块如何改善深层网络？", "向量 RAG", "回答混入批量规范化说法，得 0.5 分"],
        ["q10 暂退法训练与推理的区别", "向量/混合 RAG", "回答正确，但引用没有指向 4.6.2 标准小节"],
    ],
)
P(
    "这些案例说明检索和回答是两个相对独立的问题：检索没命中标准小节时，模型可能凭参数化知识答对；"
    "检索命中了，也可能引用到同一页面中更靠前的小节，而不是最精确的小节。后续如果要提高引用准确率，"
    "可以在生成前加一层重排，或者在生成后做“引用片段是否支持该结论”的核验。"
)
H2("讨论")
P(
    "本实验的结论有三点：第一，混合检索的 MRR 略高于向量检索，说明 BM25 的术语匹配对排序有帮助，但"
    "收益有限；第二，RAG 的主要优势体现在引用和拒答，而不是在简单概念题上提高正确率；第三，当前评测集"
    "偏常规，容易让纯 LLM 达到天花板，后续需要加入更细粒度、依赖具体实现细节的问题。"
)
P(
    "本实验的局限包括：只使用一个对话模型和一个向量模型；Hit@3/MRR 只看“是否命中标准小节”，没有评估"
    "片段内容是否真的支持答案；评分由 LLM 辅助，存在主观性和同模型偏好；没有做 chunk 大小、Top-k 或"
    " RRF 参数的消融；没有人工用户研究。这些都可以作为后续工作。"
)
P(
    "从工程角度看，系统把检索和生成解耦，使得“换模型、换语料、换评测集”都不需要改界面；从算法角度看，"
    "RRF 和同小节数量限制是本项目在常规混合检索之外增加的约束。虽然提升幅度不大，但它提供了一个可解释、"
    "可复现的基线，便于继续加查询改写、重排或引用核验。"
)

# ---------------------------------------------------------------------------
# 8 大模型使用情况说明
# ---------------------------------------------------------------------------
H1("大模型使用情况说明")
P(
    "本章如实说明本项目使用大模型和 AI agent 的情况。需要先说明：本项目的代码、实验脚本、图表和报告"
    "初稿有较高比例由电脑端 AI agent 生成；组员负责需求确认、提供 API key、运行授权和提交前核对。"
    "以下按工具、环节、提示词、占比和问题分别说明。"
)
H2("工具与调用方式")
P("本项目使用的 AI 工具和模型如表 8-1 所示。没有使用 GPT 系列、Claude、文心一言等其他模型。")
table(
    "表 8-1 使用的 AI 工具与模型",
    ["工具/模型", "调用方式", "用途"],
    [
        ["DeepSeek Harness 桌面端 agent", "本机交互式会话", "需求拆解、代码实现、调试、实验脚本、图表和报告初稿"],
        ["DeepSeek Harness 手机端 agent", "任务交接文档", "作业解读、技术方案讨论、交付清单"],
        ["Qwen2.5-7B-Instruct", "硅基流动 /chat/completions", "课程问答生成、纯 LLM 对照、答案评分"],
        ["BAAI/bge-m3", "硅基流动 /embeddings", "片段向量化、查询向量化"],
        ["《动手学深度学习》中文版", "https://zh.d2l.ai", "知识库语料"],
    ],
)
H2("具体环节与用途")
P(
    "需求与方案阶段：手机端 agent 把学习通作业要求拆成技术方案和交付清单，电脑端 agent 据此检查环境和"
    "项目结构。组员确认了方向（RAG 课程答疑）和交付形式。"
)
P(
    "数据阶段：电脑端 agent 编写抓取和清洗脚本，处理 D2L 的四个框架标签、导航和页眉页脚，完成切块和"
    "向量化。组员提供 API key，并确认了知识库范围。"
)
P(
    "代码阶段：电脑端 agent 实现 BM25、向量检索、RRF、提示词、Streamlit 页面、评测和绘图脚本。过程中"
    "遇到的本机环境问题（虚拟环境、pip 临时目录、TLS 证书链）由 agent 排查并给出绕过方案。"
)
P(
    "实验阶段：agent 生成 25 道题、运行 75 条回答、调用评分模型、计算指标并画图。组员负责确认实验"
    "口径和最终结果。"
)
P(
    "报告阶段：agent 读取课程模板，保留样式，生成 9 章初稿、插图、表格、参考文献和附录；组员负责填写"
    "个人信息、核对数据、补充仓库链接并在提交前通读。"
)
P(
    "按工作量估计，AI 辅助约占全部工作的 80%–90%；其中代码实现、实验运行和报告初稿的 AI 参与度较高，"
    "组员的人工工作主要是需求确认、账号/密钥提供、运行授权和最终审核。这个比例是估计值，不是精确统计；"
    "提交前的人工核对会改变实际比例。"
)
H2("提示词示例")
P(
    "（1）手机端交接给电脑端 agent 的任务提示（节选）："
)
codebox(
    [
        "请你在用户的 Windows 电脑上，和手机端 agent 协作完成学习通《人工智能高级大作业》：",
        "实现一个基于混合检索 RAG 的《动手学深度学习》课程答疑助手，跑出实验数据和截图，",
        "交付可复现代码；手机端负责写报告。用户基本不会写代码，请尽量直接动手完成。",
    ]
)
P(
    "（2）RAG 系统提示词（完整内容见 src/prompts.py，界面可在“查看 RAG 系统提示词”中展开）："
)
codebox(
    [
        "你是《动手学深度学习》课程答疑助手。你只能依据用户提供的【参考资料】回答，",
        "不得使用参考资料之外的知识。",
        "1. 每个事实性结论后面标注对应资料编号，例如 [1] 或 [2][3]。",
        "2. 如果没有足够信息，只回复“资料中未提及”，可建议查看原书相关章节。",
        "3. 不要编造公式、数字、实验结论或 API。",
        "4. 用中文回答，先给结论，再给依据。",
    ]
)
P("（3）答案评分提示词（节选）：")
codebox(
    [
        "你是一名课程问答阅卷老师。请根据“参考答案”判断“模型回答”的正确性。",
        "1 分：核心结论正确，覆盖主要关键点；表述可以简略。",
        "0.5 分：部分正确，遗漏决定性关键点，或含少量不准确内容。",
        "0 分：错误、答非所问或没有回答问题。",
        "只输出 JSON：{\"score\": 1, \"reason\": \"不超过80字\"}。",
    ]
)
figure("screenshots/07_rag_prompt.png", "图 8.1 界面中的 RAG 系统提示词", 12.0)
P(
    "图 8.1 是界面中展开系统提示词的截图。把提示词放在界面里，目的是让用户和助教能看到回答约束，"
    "而不是把规则藏在代码里。"
)
H2("优势与问题")
P("AI 辅助的优势主要有以下几点：")
P("（1）效率高：抓取、切块、检索、页面和报告初稿可以在较短时间内形成完整链路，适合课程项目的时间约束。")
P("（2）覆盖面广：agent 能同时处理网页解析、中文分词、向量索引、Streamlit 和 Word 排版，减少跨工具切换。")
P("（3）可迭代：提示词、检索参数和报告结构可以快速修改并重新运行，便于对比实验。")
P("（4）过程可留痕：代码、CSV、日志、图表和提示词都保存在项目中，便于复核。")
P("使用中遇到的问题主要有：")
P(
    "（1）本机环境问题：虚拟环境创建和 pip 临时目录受到 Windows 权限/沙箱限制；TLS 证书链在 certifi 与"
    "系统证书库之间表现不一致；沙箱下浏览器自动化需要额外权限。解决方式是使用系统证书信任链、调整临时"
    "目录、在允许的权限下运行截图脚本。"
)
P(
    "（2）数据问题：D2L 页面有四个框架的重复标签，直接抓取会产生大量重复片段；新版页面比预期长，最终"
    "块数超过原计划的 200–400 块；部分代码块在纯文本化后丢失缩进。解决方式是只保留 PyTorch 标签、按"
    "二级标题聚合、在报告中如实说明块数调整。"
)
P(
    "（3）模型问题：模型有时会引用同一页面的其他小节，或者在没有资料时仍尝试补充；评分模型对“简略但"
    "正确”的回答有时给 0.5 分。解决方式是通过提示词强调引用和拒答、在报告中同时看 Hit@3/MRR 和引用"
    "命中率，并对评分理由进行抽查。"
)
P(
    "（4）评测问题：20 道课程内题偏常规，纯 LLM 的正确率达到天花板，RAG 在正确率上的优势不明显；"
    "评分由 LLM 辅助，存在主观性和同模型偏好。后续需要加入更难、更依赖教材细节的问题，并引入人工评分"
    "或第二模型交叉评分。"
)
P(
    "（5）学术规范问题：AI 参与度较高，核心代码和实验分析需要组员理解并负责。本报告不隐瞒 AI 使用，"
    "第 8 章即为此目的；提交前组员应逐条核对引用、代码和实验结论。"
)
H2("规范使用说明")
P(
    "本组在项目中使用大模型和 agent 时遵循以下原则：第一，不把 AI 生成内容冒充为组员独立完成，"
    "在第 8 章如实说明参与环节和估计占比；第二，核心代码和实验结论由组员在提交前核对，确保能够解释"
    "关键设计；第三，API key 只保存在本地 .env，不进入 git、报告、截图或聊天记录；第四，引用和数字"
    "以教材和实验 CSV 为准，不凭模型记忆下结论。"
)
P(
    "同时也要看到，AI 生成内容可能存在事实错误、引用错配和代码隐藏缺陷；本报告中的结果均以项目内的"
    " CSV、图和代码为准。若后续继续修改系统，建议保留每次实验的配置和输出，避免“只留结论、不留过程”。"
)

# ---------------------------------------------------------------------------
# 9 总结与展望
# ---------------------------------------------------------------------------
H1("总结与展望")
H2("总结")
P(
    "本文实现了一个基于混合检索增强生成的《动手学深度学习》课程答疑助手。系统抓取 35 个核心小节，"
    "清洗并切分为 1,102 个片段，使用 BM25 与 bge-m3 双路检索和 RRF 融合，通过 Qwen2.5-7B-Instruct "
    "生成带引用的回答，并提供 Streamlit 单页界面。实验构建 20 道课程内题和 5 道域外题，比较三种配置，"
    "共得到 75 条回答。"
)
P(
    "结果表明：混合 RAG 的课程内平均得分为 1.000，Hit@3 为 0.900，MRR 为 0.722，引用命中率为 0.850，"
    "域外拒答率为 1.000；向量 RAG 的课程内平均得分为 0.925，Hit@3 为 0.900，MRR 为 0.706；纯 LLM 的"
    "域外拒答率只有 0.400。RAG 的主要收益体现在引用和拒答，而不是在常规概念题上提高正确率。"
)
H2("遇到的问题及解决办法")
P(
    "（1）D2L 页面有 PyTorch、TensorFlow、JAX、MXNet 四套重复标签。解决办法是解析时只保留 active 的 "
    "PyTorch 面板，删除其余标签，减少重复片段。"
)
P(
    "（2）新版页面较长，初始目标 200–400 块无法覆盖 35 页。解决办法是保留 600 字上限和 80 字重叠，接受"
    " 1,102 块的实际规模，并在报告中说明调整原因。"
)
P(
    "（3）本机 TLS 证书链在 certifi 与系统证书库之间不一致。解决办法是使用系统证书信任链并保留 TLS "
    "校验，而不是关闭验证；同时给网络请求加重试。"
)
P(
    "（4）Windows 虚拟环境和 pip 临时目录的权限问题。解决办法是使用项目内临时目录和可写的工作区，"
    "最终以 requirements.txt 和 README 记录复现步骤。"
)
P(
    "（5）评测集偏常规、纯 LLM 正确率饱和，以及 LLM 评分主观。解决办法是同时报告检索指标、引用命中率"
    "和拒答率，保留逐题理由，并在局限中说明；后续加入更难问题和人工评分。"
)
H2("成果评价")
P(
    "本系统的优点包括：第一，回答有来源，用户可以从 [编号] 追溯到具体小节和原书链接；第二，混合检索"
    "同时覆盖术语匹配和语义匹配，并加入同小节数量限制；第三，界面简单，支持切换模式、Top-k 和查看"
    "提示词；第四，数据、索引、评测和图表都有脚本，按 README 可以复现；第五，实验同时看正确性、检索、"
    "引用和拒答，避免只用单一指标评价 RAG。"
)
P(
    "局限性包括：语料只覆盖 35 个小节，不是整本教材；评测只有 25 题、一个对话模型和一个向量模型；没有"
    "做 chunk 大小、Top-k 或 RRF 参数的消融；没有人工用户研究；引用命中率只有 0.850，部分引用指向"
    "相关但不精确的小节；系统依赖远程 API，离线时无法生成回答。"
)
H2("展望")
P(
    "后续可以从四个方向改进：一是扩大语料范围，覆盖整本教材，并增加图片 OCR 或图注检索；二是加入"
    " bge-reranker 重排、查询改写和引用核验，提升复杂问题的检索和引用准确率；三是做 chunk 大小、Top-k、"
    "RRF 参数和 embedding 模型的消融实验，形成更完整的评测；四是增加多轮对话、缓存、部署和人工评测，"
    "让系统从课程项目走向可持续使用的教学工具。"
)

# ---------------------------------------------------------------------------
# 参考文献
# ---------------------------------------------------------------------------
H1("参考文献", page_break=True, numbered=False)
refs = [
    "李沐, 阿斯顿·张, 等. 动手学深度学习[EB/OL]. https://zh.d2l.ai, 2026-12-31.",
    "Robertson S, Zaragoza H. The probabilistic relevance framework: BM25 and beyond[J]. Foundations and Trends in Information Retrieval, 2009, 3(4): 333-389.",
    "Cormack G V, Clarke C L A, Büttcher S. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods[C]//Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval. 2009: 758-759.",
    "Chen J, Xiao S, Zhang P, et al. BGE M3-Embedding: Multi-lingual, multi-functionality, multi-granularity text embeddings through self-knowledge distillation[EB/OL]. arXiv:2402.03216, 2024.",
    "Qwen Team. Qwen2.5 technical report[EB/OL]. arXiv:2412.15115, 2024.",
    "Lewis P, Perez E, Piktus A, et al. Retrieval-augmented generation for knowledge-intensive NLP tasks[C]//Advances in Neural Information Processing Systems. 2020: 9459-9474.",
    "Streamlit. Streamlit documentation[EB/OL]. https://docs.streamlit.io, 2026-12-31.",
    "周志华. 机器学习[M]. 北京: 清华大学出版社, 2016.",
]
for ref in refs:
    doc.add_paragraph(ref, style="ref")

# ---------------------------------------------------------------------------
# 附录
# ---------------------------------------------------------------------------
if doc.paragraphs[-1].text.strip() != "":
    doc.add_page_break()
doc.add_paragraph("附录 部分代码", style="附录标题")
P(
    "以下只保留与检索、切块和提示词相关的关键代码，完整代码、配置和运行说明见代码仓库。"
)
appendix_code(
    [
        "def split_text(text: str, max_chars: int = 600, overlap: int = 80) -> list[str]:",
        "    text = re.sub(r\"\\n{3,}\", \"\\n\\n\", text.strip())",
        "    if len(text) <= max_chars:",
        "        return [text] if text else []",
        "    parts, start, n = [], 0, len(text)",
        "    while start < n:",
        "        end = min(start + max_chars, n)",
        "        if end < n:",
        "            floor = start + int(max_chars * 0.6)",
        "            boundary = max(text.rfind(ch, floor, end) for ch in \"。！？；!?;\")",
        "            if boundary != -1:",
        "                end = boundary + 1",
        "        chunk = text[start:end].strip()",
        "        if chunk:",
        "            parts.append(chunk)",
        "        if end >= n:",
        "            break",
        "        start = max(end - overlap, start + 1)",
        "    return parts",
        "",
        "def search_hybrid(self, query: str, top_k: int = 5, rrf_k: int = 60,",
        "                  candidate_k: int = 30, max_per_section: int = 2):",
        "    lexical = self.search_bm25(query, top_k=max(candidate_k, top_k))",
        "    vector = self.search_vector(query, top_k=max(candidate_k, top_k))",
        "    fused, bm25_rank, vector_rank = {}, {}, {}",
        "    for rank, item in enumerate(lexical, start=1):",
        "        fused[item[\"chunk_id\"]] = fused.get(item[\"chunk_id\"], 0.0) + 1.0 / (rrf_k + rank)",
        "        bm25_rank[item[\"chunk_id\"]] = rank",
        "    for rank, item in enumerate(vector, start=1):",
        "        fused[item[\"chunk_id\"]] = fused.get(item[\"chunk_id\"], 0.0) + 1.0 / (rrf_k + rank)",
        "        vector_rank[item[\"chunk_id\"]] = rank",
        "    ordered = sorted(fused.items(), key=lambda pair: pair[1], reverse=True)",
        "    # 省略同小节计数、结果组装和 Return；完整实现见 src/retrieve.py",
        "    return ordered[:top_k]",
        "",
        "RAG_SYSTEM = \"\"\"你是《动手学深度学习》课程答疑助手。你只能依据用户提供的【参考资料】回答。",
        "每个事实性结论后面标注对应资料编号，例如 [1] 或 [2][3]。",
        "如果参考资料没有足够信息，只回复“资料中未提及”。",
        "不要编造公式、数字、实验结论或 API。\"\"\"",
    ]
)

# Remove any trailing empty paragraph introduced by the appendix? Keep it simple.
doc.save(OUT)
print("saved", OUT)
print("paragraphs", len(doc.paragraphs))
