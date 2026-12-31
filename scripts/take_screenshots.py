from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMP_DIR = ROOT / "tmp" / "playwright-temp"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
os.environ["TEMP"] = str(TEMP_DIR)
os.environ["TMP"] = str(TEMP_DIR)

from urllib.parse import quote

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8501"
SHOTS = [
    ("02_softmax_hybrid.png", "分类问题为什么不能直接把类别编号当数值做线性回归？softmax 回归如何解决？", "hybrid", "5", "0"),
    ("03_resnet_hybrid_sources.png", "残差块如何改善深层网络的训练？", "hybrid", "5", "1"),
    ("04_rnn_hybrid.png", "循环神经网络（RNN）的隐藏状态如何随时间更新？", "hybrid", "5", "0"),
    ("05_attention_hybrid.png", "注意力中的掩码有什么作用？", "hybrid", "5", "0"),
    ("06_out_of_domain.png", "帮我写一封给女朋友的情书。", "hybrid", "5", "0"),
]


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        home = browser.new_context(viewport={"width": 1440, "height": 1100})
        page = home.new_page()
        page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(4000)
        page.screenshot(path=os.path.join(ROOT, "screenshots", "01_home.png"), full_page=True)
        home.close()

        prompt_context = browser.new_context(viewport={"width": 1440, "height": 1600})
        prompt_page = prompt_context.new_page()
        prompt_page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        prompt_page.wait_for_timeout(4000)
        prompt_page.get_by_text("查看 RAG 系统提示词", exact=True).first.click()
        prompt_page.wait_for_timeout(1000)
        prompt_page.screenshot(
            path=os.path.join(ROOT, "screenshots", "07_rag_prompt.png"),
            full_page=True,
        )
        print("saved 07_rag_prompt.png")
        prompt_context.close()

        for filename, question, mode, topk, sources in SHOTS:
            context = browser.new_context(viewport={"width": 1440, "height": 1100})
            page = context.new_page()
            url = (
                f"{BASE}/?q={quote(question)}&mode={mode}&topk={topk}&sources={sources}"
            )
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.get_by_text("参考来源", exact=False).first.wait_for(timeout=180000)
            page.wait_for_timeout(1200)
            path = os.path.join(ROOT, "screenshots", filename)
            page.screenshot(path=path, full_page=True)
            print("saved", filename, page.locator("body").inner_text()[:200].replace("\n", " | "))
            context.close()
        browser.close()


if __name__ == "__main__":
    main()
