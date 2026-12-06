"""Small live end-to-end test using the configured DeepSeek key.

Run:
    .venv\\Scripts\\python.exe scripts\\live_test.py

It uses 18 reviews (6 per product) to keep the API cost tiny.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import load_config
from core import load_reviews
from pipeline import LLMClient, run_pipeline


def main() -> None:
    api_key, base_url, model = load_config()
    if not api_key:
        raise SystemExit("未配置 API Key。")

    df = load_reviews(ROOT / "data" / "sample_reviews.csv")
    full = "--full" in sys.argv
    small = df if full else df.groupby("product_id").head(6).reset_index(drop=True)
    print(f"model={model} reviews={len(small)}")

    llm = LLMClient(api_key, base_url, model)
    results = run_pipeline(
        small,
        llm,
        "A",
        "FreshGo 便携榨汁机",
        progress=lambda percent, message: print(f"{percent:>3}% {message}"),
    )

    print("\nRESULT")
    print("gaps:", len(results["gaps"]))
    print("opportunities:", len(results["opportunities"]))
    print("critic:", [(item["title"], item["status"]) for item in results["critic"]])
    print("evaluation:", results["evaluation"])
    print("report chars:", len(results["report_markdown"]))
    out = ROOT / "data" / "live_test_results.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved:", out)


if __name__ == "__main__":
    main()
