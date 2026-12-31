# 课程答疑 RAG 项目 · 结果摘要（交接给手机端/组员）

更新时间：2026-12-31 17:45（Asia/Shanghai）  
项目目录：`C:\Users\35832\Documents\deepseek-harness\default-workspace\ai-final-project\`

## 一句话状态

代码、语料、检索、Streamlit 界面、25 题评测、75 条回答、指标、图表、5 个典型问题截图、
Word/PDF 报告均已完成。报告封面和第一章已填入郑洋、詹恩鸣、大数据1班、孙程、35组，公开仓库
已创建并推送：https://github.com/bsgmsgm/d2l-rag-qa。提交前只需组员做最终核对。

## 环境

- Windows 11 家庭版，Intel i7-13650HX，24 GB 内存，NVIDIA GeForce RTX 4060 Laptop GPU。
- Python 3.12.9，项目使用 `.venv`；主要版本见 `requirements.txt`、`requirements-dev.txt`。
- 对话模型：Qwen/Qwen2.5-7B-Instruct；向量模型：BAAI/bge-m3；服务：硅基流动 OpenAI 兼容 API。
- 项目运行不依赖本地 GPU 训练。

## 语料与索引

- 来源：《动手学深度学习》中文版（https://zh.d2l.ai），35 个核心小节。
- 页面分布：预备知识 6、线性回归 5、线性分类 3、多层感知机 4、深度学习计算 4、卷积网络 5、
  现代卷积网络 4、循环网络 2、注意力机制 2。
- 清洗：删除导航、页眉页脚、局部目录；每个框架标签只保留 PyTorch；数学公式保留 LaTeX 文本；
  图片不进入语料但保留图注。
- 切块：按二级标题聚合，单块上限 600 字，相邻重叠 80 字，最小 30 字。
- 规模：35 页、237 个二级小节、1,102 个片段；抓取正文约 491,297 字符，切块后文本 560,340 字符；
  片段最短 81、中位 557、平均 508.5、最长 600 字。
- 向量：1,102×1,024，L2 归一化；另建 BM25 索引。

## 实现

- `src/crawl.py`：抓取、清洗、保存 `data/raw/*.json`。
- `src/build_index.py`：切块、向量化、保存 `data/chunks.jsonl`、`data/embeddings.npy`、`data/corpus_stats.json`。
- `src/retrieve.py`：jieba + BM25Okapi；bge-m3 余弦；RRF（k=60，候选各 30，同小节最多 2 块）。
- `src/rag.py`：`answer_question(question, mode, top_k)`；配置为纯 LLM、BM25、向量 RAG、混合 RAG。
- `src/prompts.py`：RAG 系统提示词强调“只能依据资料、逐条引用、资料不足拒答”。
- `src/app.py`：Streamlit 单页；侧栏模式/Top-k/提示词；主区输入、回答、来源展开；支持
  `?q=...&mode=...&topk=...&sources=1` 自动演示参数。

## 评测

- 评测集：20 道课程内题（带参考答案和标准小节）+ 5 道域外题（天气、情书、世界杯、红烧肉、东京旅游）。
- 三种配置：纯 LLM、向量 RAG、混合 RAG；Top-k=5；共 75 条回答。
- 评分：答案正确性 0/0.5/1；Hit@3/MRR 只对 RAG 配置；引用命中率按回答 [编号] 是否指向标准小节；
  域外拒答率按是否明确拒答；评分理由保存在 `eval/scores.jsonl`。

### 总体结果

| 配置 | 课程内平均分 | Hit@3 | MRR | 引用命中率 | 域外拒答率 |
|---|---:|---:|---:|---:|---:|
| 纯 LLM | 1.000 | — | — | — | 0.400 |
| 向量 RAG | 0.925 | 0.900 | 0.706 | 0.850 | 1.000 |
| 混合 RAG | 1.000 | 0.900 | 0.722 | 0.850 | 1.000 |

- 课程内共 20 题；每个 RAG 配置有 3 道引用未命中标准小节（涉及 q10、q12、q13、q17）。
- 混合 RAG 的 MRR 略高于向量 RAG；Hit@3 相同。
- 纯 LLM 的 5 道域外题中拒答 2 道（天气、世界杯），对情书、红烧肉、旅游行程直接作答。
- 平均耗时：纯 LLM 4.44s、向量 RAG 3.93s、混合 RAG 3.87s（含网络）。
- 纯 LLM 在课程内达到 1.000，存在天花板效应；RAG 的主要收益在引用和拒答。

### 失败/观察

- q05 向量 RAG：标准小节排名第 5，Hit@3 为假，但回答正确。
- q12 向量/混合 RAG：标准小节未进前 3，引用未命中。
- q19 混合 RAG：标准小节排名第 4，Hit@3 为假。
- q17 向量 RAG：回答混入“批量规范化保持损失曲面平滑”的说法，得 0.5 分。
- q10 向量/混合 RAG：回答正确，但引用没有指向 4.6.2 标准小节。

## 产物清单

- 报告 Word：`report/课程答疑助手_实验报告.docx`（41 页，Word 排版；目录和“共 41 页”已按 Word 校准）。
- 报告 PDF：`report/课程答疑助手_实验报告.pdf`（55 页，LibreOffice 排版；目录和“共 55 页”已按 PDF 校准）。
- 说明：Word 与 PDF 使用不同排版引擎，分页不同；两个文件各自的目录页码与总页数都按自身排版校准。
  报告封面和 1.1 已填真实信息；第 1.1 的代码仓库链接为 https://github.com/bsgmsgm/d2l-rag-qa。
- 评测 CSV：`eval/results.csv`；逐题回答明细：`eval/generations.jsonl`；评分明细：`eval/scores.jsonl`；
  汇总：`eval/metrics.json`。
- 图：`figures/`（架构、流程、语料长度、三配置正确性、检索指标、拒答率）。
- 截图：`screenshots/`（首页、softmax、残差块来源、RNN、注意力掩码、域外拒答、RAG 提示词）。
- 可复现代码：`src/`、`data/`、`eval/`、`scripts/`、`README.md`、`requirements.txt`、`.env.example`。
- 代码仓库：已创建并推送公开仓库 https://github.com/bsgmsgm/d2l-rag-qa。

## AI 使用情况（供报告第 8 章）

- 工具：DeepSeek Harness 桌面端 agent（本机代码/数据/实验/报告）；DeepSeek Harness 手机端 agent
  （作业解读/方案/交接）；硅基流动 API（Qwen2.5-7B-Instruct 对话与评分、BAAI/bge-m3 向量）。
- 没有使用 GPT 系列、Claude、文心一言等其他模型。
- 主要环节：需求拆解、环境搭建、抓取清洗、切块、BM25/向量/RRF 检索、提示词、Streamlit 页面、
  75 条评测、评分、图表、报告初稿。
- 估计占比：AI 辅助工作量约 80%–90%；组员负责需求确认、提供 API key/运行授权、实验口径确认和
  提交前审核。这个比例是估计值，提交前由组员按实际情况调整。
- 典型提示词：见报告第 8.3 节；RAG 系统提示词也在界面侧栏可展开查看。
- 遇到的问题：D2L 四套框架标签重复；新版页面较长、块数从计划的 200–400 增至 1,102；
  本机 venv/pip 临时目录权限问题；TLS 证书链在 certifi 与系统证书库之间不一致；
  Word 自动 PDF 导出在本机挂起（报告 PDF 改用 LibreOffice 排版，目录与页数单独校准）；
  评分模型对“简略但正确”的回答有时给 0.5 分；课程内题偏常规导致纯 LLM 天花板。

## 运行步骤

```powershell
cd C:\Users\35832\Documents\deepseek-harness\default-workspace\ai-final-project
.\.venv\Scripts\Activate.ps1
streamlit run src/app.py
```

- 页面：http://localhost:8501
- 重新评测：`python eval/run_eval.py` → `python eval/score_eval.py` → `python eval/analyze.py`
- 重新抓取/建索引（可选）：`python -m src.crawl` → `python -m src.build_index`
- 截图：先启动 Streamlit，再运行 `python scripts/take_screenshots.py`（需要 Edge/Playwright）
- 报告：`python scripts/build_report.py`（需要课程模板和 `report/report_config.json`）

## 已收到的信息

- 组长：郑洋（250508170143）；组员：詹恩鸣（250508170139）。
- 班级：大数据1班；指导教师：孙程；组号：35组。
- 公开仓库：https://github.com/bsgmsgm/d2l-rag-qa（已创建，公开）。
- 仍需组员在提交前核对：报告第 1 章、第 7 章实验数字、第 8 章 AI 使用说明、README 和公开仓库链接。

## 提交前检查

- 报告封面和 1.1 的占位符已替换；报告中的代码仓库链接已填。
- 公开仓库根目录 README 五要素齐全，`requirements.txt`、`.env.example`、`.gitignore` 存在。
- `.env` 不进 git；报告、截图、README 不含 API key。
- 组队信息正确；zip 命名为“组长姓名-报告名”，内含 Word + PDF。
- 如提交前再改报告，需要重新更新目录和页数；Word 与 PDF 分页不同，需分别校准。
