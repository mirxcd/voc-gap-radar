"""Run a live evaluation against the included gold set.

Usage:
    .venv\\Scripts\\python.exe evaluate.py

Requires an LLM API key in .env. The script compares:
1. A one-shot baseline: one simple prompt per batch, pain themes only.
2. The full pipeline: structured extraction + evidence + critic.

Both are scored on the same 57-review gold set. Results are written to
data/evaluation.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config import load_config
from core import load_reviews, normalize_theme
from pipeline import LLMClient, extract_reviews, load_gold_set

BASELINE_SYSTEM = """你是产品分析助手。请从每条亚马逊评论中提取主要痛点主题。
只能使用以下 theme key：blending_power, battery_life, leakage, cleaning, noise,
portability, capacity, charging, durability, customer_service, design, price_value, other。
只输出 JSON。"""

BASELINE_USER = """请分析下面这批评论。每条评论包含 review_id、product_name、rating、title、body。

评论：
{{REVIEWS}}

输出格式：
{"reviews":[{"review_id":"A-001","themes":["blending_power"]}]}

规则：
1. 每条评论都出现一次，review_id 原样返回。
2. themes 只放主要痛点；没有痛点就返回空数组。
3. 只输出 JSON。"""


def baseline_extract(llm: LLMClient, df: pd.DataFrame, batch_size: int = 8) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for start in range(0, len(df), batch_size):
        batch = df.iloc[start : start + batch_size]
        records = [
            {
                "review_id": row.review_id,
                "product_name": row.product_name,
                "rating": None if pd.isna(row.rating) else int(row.rating),
                "title": row.title,
                "body": row.body,
            }
            for row in batch.itertuples()
        ]
        user = BASELINE_USER.replace(
            "{{REVIEWS}}", json.dumps(records, ensure_ascii=False, indent=2)
        )
        result = llm.chat_json(BASELINE_SYSTEM, user, max_tokens=3000)
        for item in result.get("reviews", []):
            if not isinstance(item, dict):
                continue
            rid = str(item.get("review_id", ""))
            raw_themes = item.get("themes") or []
            if isinstance(raw_themes, str):
                raw_themes = [raw_themes]
            found[rid] = {normalize_theme(theme) for theme in raw_themes}
    return found


def recall(gold: pd.DataFrame, found: dict[str, set[str]]) -> float:
    if gold.empty:
        return 0.0
    hits = sum(
        1
        for row in gold.itertuples()
        if normalize_theme(row.expected_theme) in found.get(str(row.review_id), set())
    )
    return round(hits / len(gold), 3)


def main() -> None:
    api_key, base_url, model = load_config()
    if not api_key:
        raise SystemExit("未配置 API Key。请在 .env 中填入 LLM_API_KEY。")

    df = load_reviews(ROOT / "data" / "sample_reviews.csv")
    gold = load_gold_set(df)
    if gold is None or gold.empty:
        raise SystemExit("找不到可用的 gold set。")

    llm = LLMClient(api_key, base_url, model)

    print(f"模型：{model}")
    print(f"评论数：{len(df)} · Gold set：{len(gold)}")

    print("\n[1/2] 运行 one-shot baseline...")
    baseline_found = baseline_extract(llm, df)
    baseline_recall = recall(gold, baseline_found)

    print("[2/2] 运行完整 Agent pipeline...")
    extractions = extract_reviews(llm, df)
    agent_found: dict[str, set[str]] = {}
    for extraction in extractions:
        rid = str(extraction.get("review_id", ""))
        themes = {
            normalize_theme(item.get("theme", ""))
            for field in ("pain_points", "delights")
            for item in (extraction.get(field) or [])
            if isinstance(item, dict)
        }
        agent_found[rid] = themes
    agent_recall = recall(gold, agent_found)

    evaluation = {
        "model": model,
        "reviews": len(df),
        "gold_set": len(gold),
        "baseline_recall": baseline_recall,
        "agent_recall": agent_recall,
        "delta": round(agent_recall - baseline_recall, 3),
        "note": "Gold set labels are synthetic in the included sample; replace with real labels before citing results.",
    }
    out = ROOT / "data" / "evaluation.json"
    out.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n结果")
    print(f"  baseline recall: {baseline_recall:.0%}")
    print(f"  agent recall:    {agent_recall:.0%}")
    print(f"  delta:           {evaluation['delta']:+.0%}")
    print(f"\n已保存到 {out}")


if __name__ == "__main__":
    main()
