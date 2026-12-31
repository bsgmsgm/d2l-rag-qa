from __future__ import annotations

import re

import jieba

# Only remove high-frequency function words and punctuation.  Negations such as
# "不" are kept because they can change the meaning of a technical statement.
STOPWORDS = {
    "的", "了", "和", "是", "在", "我", "有", "就", "人", "都", "一个", "上",
    "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好",
    "自己", "这", "那", "什么", "怎么", "为什么", "如何", "请问", "吗", "呢",
    "吧", "请", "解释", "一下", "可以", "以及", "与", "及", "或", "及其", "其中",
    "通过", "对于", "关于", "如果", "那么", "因为", "所以", "但是", "而", "其",
    "这个", "那个", "这些", "那些", "我们", "你们", "他们", "它们", "进行", "需要",
}

_PUNCT = re.compile(r"^[\s\W_]+$", flags=re.UNICODE)


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for token in jieba.lcut(text.lower()):
        token = token.strip()
        if not token or token in STOPWORDS or _PUNCT.match(token):
            continue
        tokens.append(token)
    return tokens


def clean_for_display(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text.strip())
