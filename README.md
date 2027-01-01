# 《动手学深度学习》课程答疑助手

基于**混合检索增强生成（RAG）**的课程答疑系统。知识库来自《动手学深度学习》中文版
（https://zh.d2l.ai），检索端使用 **BM25 + bge-m3 向量 + RRF 融合**，生成端使用
**Qwen2.5-7B-Instruct**，界面使用 **Streamlit**。

> 课程项目 · 2 人组 · 大数据1班 · 指导教师：孙程 · 35组
> 组长：郑洋（250508170143）；组员：詹恩鸣（250508170139）
> 课程报告（Word/PDF）随作业提交包提交，公开仓库只保留代码、数据、评测和截图。
> 仓库：https://github.com/bsgmsgm/d2l-rag-qa

![首页](screenshots/01_home.png)

## 项目简介与功能

课程教材章节多、公式和代码多，通用大模型回答时容易脱离教材，甚至编造公式或 API。本项目把回答
限制在教材片段内，并要求逐条标注来源，适合课程答疑和学习检索。

主要功能：

- **知识库**：35 个核心小节、237 个二级小节、1,102 个片段，覆盖预备知识、线性模型、多层感知机、
  深度学习计算、卷积网络、现代卷积网络、循环网络和注意力机制。
- **混合检索**：BM25 关键词检索 + bge-m3 语义向量检索 + RRF 排名融合，Top-k 可调。
- **三种对照配置**：纯 LLM、向量 RAG、混合 RAG，用于比较检索对回答的影响。
- **引用与拒答**：系统提示词要求每个事实性结论带 `[编号]`；资料不足时回复“资料中未提及”。
- **Streamlit 界面**：侧栏选择模式/Top-k/查看提示词，主区输入问题、显示回答、展开来源。
- **可复现评测**：20 道课程内题 + 5 道域外题，75 条回答，输出 CSV、指标和图表。
- **可复现实验脚本**：抓取、切块、建索引、评测、评分、画图、截图和报告生成脚本。

## 环境依赖与安装

本项目在 Windows 11、Python 3.12.9 上开发和测试。核心运行不依赖本地 GPU，对话和向量计算通过
硅基流动的 OpenAI 兼容 API 完成。

### 1. 创建虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

如果遇到 PowerShell 执行策略限制，可以使用：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux/macOS：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 安装依赖

```powershell
pip install -r requirements.txt
```

如果还需要运行截图、报告生成等辅助脚本：

```powershell
pip install -r requirements-dev.txt
```

`requirements-dev.txt` 会额外安装 `python-docx`、`playwright` 和 `pypdf`。截图脚本默认使用本机
Microsoft Edge；其他平台需要先安装 Playwright 浏览器并调整脚本中的 `channel`。

### 3. 配置 API key

复制 `.env.example` 为 `.env`，在本地填写硅基流动 API key：

```env
SILICONFLOW_API_KEY=你的key
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
CHAT_MODEL=Qwen/Qwen2.5-7B-Instruct
EMBED_MODEL=BAAI/bge-m3
```

`.env` 已在 `.gitignore` 中，不会被提交或公开。仓库里只保留 `.env.example`。请不要把 key 写进
代码、README、截图或报告。

## 运行教程与使用说明

### 直接运行（推荐）

仓库已经包含切好的语料和向量索引，直接启动界面即可：

```powershell
streamlit run src/app.py
```

浏览器打开 `http://localhost:8501`。页面操作：

1. 在侧栏选择检索模式：纯 LLM、BM25、向量 RAG 或混合 RAG；
2. 调整 Top-k，默认 5；
3. 在主区输入课程问题，点击“提问”；
4. 查看回答和引用编号，展开“参考来源”查看片段、排名、相似度和原书链接；
5. 侧栏的“查看 RAG 系统提示词”可以查看当前引用和拒答约束。

### 重新抓取与建索引（可选）

如果想从原站重新构建知识库（需要 API key）：

```powershell
python -m src.crawl
python -m src.build_index
```

`src.crawl` 会抓取 35 个页面并保存到 `data/raw/`；`src.build_index` 会重新切块、生成
`data/chunks.jsonl` 和 `data/embeddings.npy`。仓库已经包含这些生成结果，正常使用不需要重跑。

### 运行评测（可选）

```powershell
python eval/run_eval.py
python eval/score_eval.py
python eval/analyze.py
```

- `run_eval.py`：按 `eval/questions.jsonl` 运行纯 LLM、向量 RAG、混合 RAG 三种配置，输出
  `eval/generations.jsonl` 和 `eval/generations.csv`。它会跳过已有的 `(题目, 配置)`，便于中断后续跑。
- `score_eval.py`：对课程内题调用评分提示词，对域外题按是否拒答判定，输出 `eval/results.csv`
  和 `eval/scores.jsonl`。同样支持断点续跑。
- `analyze.py`：汇总 Hit@3、MRR、正确性、引用命中率和拒答率，输出 `eval/metrics.json` 和
  `figures/fig_eval_*.png`。

重新跑之前如果要强制覆盖已有结果，请先备份或删除 `eval/generations.jsonl` 和
`eval/scores.jsonl`。

### 报告排版（可选）

`scripts/build_report.py` 使用课程模板和 `report/report_config.json` 生成报告 Word；随后需要
用 Word 更新目录和页码，再导出 PDF。报告生成依赖课程模板，公开仓库没有包含报告正文和个人信息。
截图脚本 `scripts/take_screenshots.py` 需要先启动 Streamlit，并需要 Playwright + Edge。

## 项目目录结构

```text
.
├─ src/
│  ├─ crawl.py              # 抓取 D2L 页面、清洗、保存 raw JSON
│  ├─ build_index.py        # 按二级标题切块、生成向量、保存统计
│  ├─ retrieve.py           # BM25、向量检索、RRF、同小节数量限制
│  ├─ rag.py                # RAG 问答入口
│  ├─ prompts.py            # RAG 与纯 LLM 提示词
│  ├─ llm.py               # 对话/向量 API 封装
│  ├─ http_client.py        # 带系统证书链和重试的 HTTP 会话
│  ├─ config.py             # 路径、模型名、35 个页面列表
│  ├─ text_utils.py         # jieba 分词与停用词
│  └─ app.py                # Streamlit 单页界面
├─ data/
│  ├─ raw/                  # 35 个页面的原始 JSON
│  ├─ chunks.jsonl          # 1,102 个片段
│  ├─ embeddings.npy        # 1,102×1,024 向量
│  ├─ embedding_ids.json    # 向量与片段顺序
│  ├─ corpus_stats.json     # 语料统计
│  ├─ pages_summary.json    # 页面汇总
│  └─ README.md             # 数据来源与许可
├─ eval/
│  ├─ questions.jsonl       # 20 道课程内题 + 5 道域外题
│  ├─ run_eval.py           # 生成 75 条回答
│  ├─ score_eval.py         # 评分与汇总
│  ├─ analyze.py            # 指标与图表
│  ├─ generations.jsonl     # 回答与检索明细
│  ├─ generations.csv       # 回答清单
│  ├─ results.csv           # 最终逐题结果
│  ├─ scores.jsonl          # 评分明细
│  └─ metrics.json          # 汇总指标
├─ figures/                 # 架构图、流程图、实验图
├─ screenshots/             # 界面截图（含 RAG 提示词）
├─ scripts/
│  ├─ make_diagrams.py      # 生成架构图和流程图
│  ├─ take_screenshots.py   # Playwright 自动截图
│  ├─ build_report.py       # 课程报告 Word 生成
│  └─ make_pdf_variant.py   # PDF 排版目录同步辅助脚本
├─ requirements.txt
├─ requirements-dev.txt
├─ .env.example
├─ .gitignore
└─ README.md
```

## 实验结果样例展示

评测集为 20 道课程内题 + 5 道域外题，三种配置共 75 条回答。评分为 0/0.5/1 分，Hit@3/MRR
用于检索，引用命中率用于引用，域外拒答率用于拒答。

| 配置 | 课程内平均分 | Hit@3 | MRR | 引用命中率 | 域外拒答率 |
|---|---:|---:|---:|---:|---:|
| 纯 LLM | 1.000 | — | — | — | 0.400 |
| 向量 RAG | 0.925 | 0.900 | 0.706 | 0.850 | 1.000 |
| 混合 RAG | 1.000 | 0.900 | 0.722 | 0.850 | 1.000 |

![三配置正确性](figures/fig_eval_accuracy.png)

![检索指标](figures/fig_eval_retrieval.png)

![域外拒答](figures/fig_eval_refusal.png)

观察：

- 课程内 20 题较常规，Qwen2.5-7B-Instruct 的参数化知识已经能覆盖，纯 LLM 和混合 RAG 都达到
  1.000，出现明显的天花板效应。
- 混合 RAG 的 MRR 为 0.722，略高于向量 RAG 的 0.706；两者 Hit@3 都是 0.900。
- 引用命中率两者都是 0.850，说明每个 RAG 配置的 20 道题中各有 17 道至少引用到了标准小节。
- 域外拒答率是 RAG 最明显的收益：向量/混合 RAG 为 1.000，纯 LLM 为 0.400；纯 LLM 对情书、
  红烧肉和旅游行程会直接作答，而 RAG 按提示词拒答。

典型界面：

![混合 RAG 回答](screenshots/02_softmax_hybrid.png)

![参考来源](screenshots/03_resnet_hybrid_sources.png)

![域外拒答](screenshots/06_out_of_domain.png)

## 数据与许可

- 教材来源：《动手学深度学习》中文版（https://zh.d2l.ai）。
- 抓取范围、清洗规则和许可说明见 `data/README.md`。
- 教材文字内容版权归原作者所有，采用 CC BY-SA 4.0 许可（具体以原站/官方仓库声明为准）。
- 本项目仅用于课程学习与非商业答疑实验；每个片段保留原书 URL。
- 本项目代码采用 MIT 许可，详见 `LICENSE`。

## 已知限制

- 语料只覆盖 35 个核心小节，不是整本教材。
- 图片和示意图不能直接检索；代码块纯文本化后可能丢失缩进。
- 评测只有 25 道题；课程内题偏常规，纯 LLM 的正确率出现天花板。
- 评分由 LLM 辅助，存在主观性；仅使用一个对话模型和一个向量模型。
- 没有做 chunk 大小、Top-k 或 RRF 参数的消融，也没有人工用户研究。
- 系统依赖远程 API；断网或 key 不可用时不能生成回答。

## 大模型使用说明

本项目在课程作业期间使用了 AI agent 和远程大模型：

- **DeepSeek Harness 桌面端 agent**：协助环境搭建、代码实现、代码纠错、环境问题排查、评测脚本、图表和报告初稿整理。
- **硅基流动 API**：Qwen2.5-7B-Instruct 用于问答和评分，BAAI/bge-m3 用于向量化。
- **组员工作**：提出需求与方案、确定功能方向、复现实验、核对结果、修改并定稿报告、提供 API key/运行环境。
- **AI 辅助占比**：约 45%；AI 主要参与环境搭建、代码实现与纠错、环境问题排查、评测脚本和报告初稿整理。

详细参与环节、提示词示例、估计占比和问题总结见课程报告第 8 章。AI 生成内容可能存在事实错误、
引用错配和代码缺陷，使用前请核对 `eval/results.csv`、图表和关键代码。
