"""Run the live pipeline on data/my_reviews.csv and save the result."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import load_config
from core import load_reviews
from pipeline import LLMClient, run_pipeline

INPUT = ROOT / "data" / "my_reviews.csv"
OUTPUT = ROOT / "data" / "my_results.json"
REPORT = ROOT / "data" / "my_report.md"
OUR_PRODUCT_ID = "A"
OUR_PRODUCT_NAME = "magic bullet Portable Blender MBPB50100 Silver"


def main() -> None:
    api_key, base_url, model = load_config()
    if not api_key:
        raise SystemExit("未配置 API Key。")
    if not INPUT.exists():
        raise SystemExit(f"找不到 {INPUT}")

    df = load_reviews(INPUT)
    print(f"model={model} reviews={len(df)} products={df['product_id'].nunique()}")

    llm = LLMClient(api_key, base_url, model)
    results = run_pipeline(
        df,
        llm,
        OUR_PRODUCT_ID,
        OUR_PRODUCT_NAME,
        progress=lambda percent, message: print(f"{percent:>3}% {message}"),
    )
    OUTPUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT.write_text(results["report_markdown"], encoding="utf-8")

    print("\nRESULT")
    print("gaps:", len(results["gaps"]))
    print("opportunities:", len(results["opportunities"]))
    for item in results["opportunities"]:
        print(f"- {item['title']} ({item.get('type')}, {item.get('confidence')})")
    print("critic:", [(item["title"], item["status"]) for item in results["critic"]])
    print("evaluation:", results["evaluation"])
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
