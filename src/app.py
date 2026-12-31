from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Allow `streamlit run src/app.py` from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import API_KEY, CHAT_MODEL, EMBED_MODEL
from src.prompts import RAG_SYSTEM
from src.rag import VALID_MODES, answer_question
from src.retrieve import get_retriever

st.set_page_config(
    page_title="D2L 课程答疑助手",
    page_icon="📘",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    [data-testid="stToolbar"] {visibility: hidden;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stChatMessage {border-radius: 12px;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def load_stats() -> dict:
    retriever = get_retriever()
    return {
        "pages": len({c["page_id"] for c in retriever.chunks}),
        "chunks": len(retriever.chunks),
        "chars": sum(c["char_count"] for c in retriever.chunks),
        "sections": len({(c["page_id"], c["section"]) for c in retriever.chunks}),
    }


stats = load_stats()

st.title("《动手学深度学习》课程答疑助手")
st.caption("混合检索 RAG · BM25 + bge-m3 向量 + RRF · 回答必须标注来源")

with st.sidebar:
    st.header("📚 知识库")
    st.metric("教材页面", f"{stats['pages']} 页")
    st.metric("检索片段", f"{stats['chunks']} 块")
    st.caption(f"{stats['sections']} 个二级小节 · {stats['chars']:,} 字符")
    st.divider()
    query_mode = st.query_params.get("mode", "hybrid")
    if query_mode not in VALID_MODES:
        query_mode = "hybrid"
    mode = st.selectbox(
        "检索模式",
        options=list(VALID_MODES.keys()),
        format_func=lambda key: VALID_MODES[key],
        index=list(VALID_MODES.keys()).index(query_mode),
    )
    try:
        default_top_k = max(1, min(8, int(st.query_params.get("topk", 5))))
    except (TypeError, ValueError):
        default_top_k = 5
    top_k = st.slider("Top-k（交给模型的片段数）", min_value=1, max_value=8, value=default_top_k)
    if mode == "llm_only":
        st.warning("纯 LLM 模式不使用知识库，只用于对照实验。")
    elif mode == "hybrid":
        st.info("混合模式：BM25 与向量各取候选，RRF 融合，同一小节最多保留 2 块。")
    elif mode == "bm25":
        st.info("BM25 只按关键词匹配，适合术语密集的问题。")
    elif mode == "vector":
        st.info("向量模式按语义相似度检索，适合换一种说法提问。")
    st.divider()
    st.caption(f"对话模型：{CHAT_MODEL}")
    st.caption(f"向量模型：{EMBED_MODEL}")
    with st.expander("查看 RAG 系统提示词"):
        st.code(RAG_SYSTEM, language="text")
    if not API_KEY:
        st.error("未读取到 API key，请检查 .env 文件。")

if "last_answer" not in st.session_state:
    st.session_state.last_answer = None

auto_q = st.query_params.get("q", "").strip()
with st.form("qa-form", clear_on_submit=False):
    question = st.text_area(
        "请输入你的课程问题",
        value=auto_q,
        placeholder="例如：Softmax 回归和线性回归有什么区别？",
        height=90,
    )
    submitted = st.form_submit_button("提问", type="primary", use_container_width=True)

if submitted:
    if not question.strip():
        st.warning("请先输入问题。")
    else:
        with st.spinner("正在检索资料并生成答案……"):
            st.session_state.last_answer = answer_question(question.strip(), mode=mode, top_k=top_k)
        st.rerun()

# Optional demo URL: ?q=...&mode=hybrid&topk=5&sources=1
# It makes screenshot/video reproduction deterministic without manual typing.
if auto_q and auto_q != st.session_state.get("auto_answered_q"):
    with st.spinner("正在检索资料并生成答案……"):
        st.session_state.last_answer = answer_question(auto_q, mode=mode, top_k=top_k)
    st.session_state.auto_answered_q = auto_q

result = st.session_state.last_answer
if result:
    with st.chat_message("user"):
        st.markdown(result["question"])
    with st.chat_message("assistant"):
        st.markdown(result["answer"])
        if result["sources"]:
            with st.expander(
                f"参考来源（{len(result['sources'])} 条）",
                expanded=bool(st.query_params.get("sources")),
            ):
                for index, source in enumerate(result["sources"], start=1):
                    st.markdown(
                        f"**[{index}] 《{source['source_title']}》 / {source['section']}**"
                    )
                    st.write(source["text"])
                    meta = []
                    if source.get("bm25_rank"):
                        meta.append(f"BM25 第 {source['bm25_rank']} 位")
                    if source.get("vector_rank"):
                        meta.append(f"向量第 {source['vector_rank']} 位")
                    if source.get("vector_score") is not None:
                        meta.append(f"向量相似度 {source['vector_score']:.3f}")
                    if meta:
                        st.caption(" · ".join(meta))
                    st.markdown(f"[查看原书对应页面]({source['url']})")
                    if index < len(result["sources"]):
                        st.divider()
        else:
            st.caption("本次为纯 LLM 对照模式，没有使用知识库来源。")
