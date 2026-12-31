from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"
EMBEDDINGS_PATH = DATA_DIR / "embeddings.npy"
EMBEDDING_IDS_PATH = DATA_DIR / "embedding_ids.json"
STATS_PATH = DATA_DIR / "corpus_stats.json"
FIGURES_DIR = ROOT / "figures"
SCREENSHOTS_DIR = ROOT / "screenshots"
EVAL_DIR = ROOT / "eval"

load_dotenv(ROOT / ".env")

SILICONFLOW_BASE_URL = os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1").rstrip("/")
CHAT_MODEL = os.getenv("CHAT_MODEL", "Qwen/Qwen2.5-7B-Instruct")
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-m3")
API_KEY = os.getenv("SILICONFLOW_API_KEY", "")

# 这些页面覆盖预备知识、线性模型、多层感知机、深度学习计算、卷积网络、
# 现代卷积网络、循环网络与注意力机制，共 35 个核心小节。
PAGES = [
    ("p01_ndarray", "chapter_preliminaries/ndarray.html"),
    ("p02_pandas", "chapter_preliminaries/pandas.html"),
    ("p03_linear_algebra", "chapter_preliminaries/linear-algebra.html"),
    ("p04_calculus", "chapter_preliminaries/calculus.html"),
    ("p05_autograd", "chapter_preliminaries/autograd.html"),
    ("p06_probability", "chapter_preliminaries/probability.html"),
    ("p07_linear_regression", "chapter_linear-regression/linear-regression.html"),
    ("p08_linear_regression_scratch", "chapter_linear-regression/linear-regression-scratch.html"),
    ("p09_linear_regression_concise", "chapter_linear-regression/linear-regression-concise.html"),
    ("p10_generalization", "chapter_linear-regression/generalization.html"),
    ("p11_weight_decay", "chapter_linear-regression/weight-decay.html"),
    ("p12_softmax_regression", "chapter_linear-classification/softmax-regression.html"),
    ("p13_softmax_regression_scratch", "chapter_linear-classification/softmax-regression-scratch.html"),
    ("p14_classification", "chapter_linear-classification/classification.html"),
    ("p15_mlp", "chapter_multilayer-perceptrons/mlp.html"),
    ("p16_mlp_implementation", "chapter_multilayer-perceptrons/mlp-implementation.html"),
    ("p17_backprop", "chapter_multilayer-perceptrons/backprop.html"),
    ("p18_dropout", "chapter_multilayer-perceptrons/dropout.html"),
    ("p19_model_construction", "chapter_builders-guide/model-construction.html"),
    ("p20_parameters_state_memory", "chapter_builders-guide/parameters-state-memory.html"),
    ("p21_init", "chapter_builders-guide/init.html"),
    ("p22_saving_loading", "chapter_builders-guide/saving-loading.html"),
    ("p23_why_conv", "chapter_convolutional-neural-networks/why-conv.html"),
    ("p24_conv_layer", "chapter_convolutional-neural-networks/conv-layer.html"),
    ("p25_padding_strides", "chapter_convolutional-neural-networks/padding-and-strides.html"),
    ("p26_channels", "chapter_convolutional-neural-networks/channels.html"),
    ("p27_pooling", "chapter_convolutional-neural-networks/pooling.html"),
    ("p28_alexnet", "chapter_convolutional-modern/alexnet.html"),
    ("p29_blocks", "chapter_convolutional-modern/blocks.html"),
    ("p30_batch_norm", "chapter_convolutional-modern/batch-norm.html"),
    ("p31_resnet", "chapter_convolutional-modern/resnet.html"),
    ("p32_sequence", "chapter_recurrent-neural-networks/sequence.html"),
    ("p33_rnn", "chapter_recurrent-neural-networks/rnn.html"),
    ("p34_qkv", "chapter_attention/queries-keys-values.html"),
    ("p35_attention_scoring", "chapter_attention/attention-scoring.html"),
]

D2L_BASE_URL = "https://zh.d2l.ai"
