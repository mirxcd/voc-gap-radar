"""Offline smoke test for the live pipeline using a deterministic mock LLM."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import load_reviews
from pipeline import run_pipeline


class MockLLM:
    model = "mock"

    def __init__(self, bodies: dict[str, str]):
        self.bodies = bodies

    def chat_json(self, system: str, user: str, max_tokens: int = 4000):
        if "产品研究员" in system:
            start = user.find("[")
            end = user.find("]\n\n输出格式")
            batch = json.loads(user[start : end + 1])
            reviews = []
            for review in batch:
                reviews.append(
                    {
                        "review_id": review["review_id"],
                        "scenario": "test",
                        "sentiment": "negative",
                        "pain_points": [
                            {
                                "theme": "blending_power",
                                "detail": "test pain",
                                "severity": 4,
                                "quote": review["body"],
                            }
                        ],
                        "delights": [],
                        "desired_outcome": "test",
                    }
                )
            return {"reviews": reviews}
        if "产品经理" in system:
            quote = self.bodies["A-001"]
            return {
                "opportunities": [
                    {
                        "title": "测试机会",
                        "type": "catch_up",
                        "confidence": "high",
                        "target_user": "测试用户",
                        "insight": "测试洞察",
                        "solution": "测试方案",
                        "evidence": [
                            {
                                "review_id": "A-001",
                                "quote": quote,
                                "product": "FreshGo 便携榨汁机",
                                "why": "测试证据",
                            }
                        ],
                        "risks": ["测试风险"],
                        "validation_plan": "测试验证",
                    }
                ]
            }
        if "证据审查" in system:
            return {
                "checks": [
                    {
                        "title": "测试机会",
                        "status": "supported",
                        "issues": [],
                        "suggested_fix": "",
                    }
                ]
            }
        return {}


def main() -> None:
    df = load_reviews(ROOT / "data" / "sample_reviews.csv")
    small = df[df["product_id"].isin(["A", "B"])].groupby("product_id").head(4).reset_index(drop=True)
    mock = MockLLM(df.set_index("review_id")["body"].to_dict())
    messages = []
    results = run_pipeline(
        small,
        mock,
        "A",
        "FreshGo 便携榨汁机",
        progress=lambda percent, message: messages.append((percent, message)),
    )
    assert results["opportunities"], "no opportunities"
    assert results["report_markdown"].startswith("# VOC Gap Radar")
    assert results["evaluation"]["evidence_quotes"] == 1
    print("smoke test OK")
    print("reviews:", len(small))
    print("gaps:", len(results["gaps"]))
    print("opportunities:", len(results["opportunities"]))
    print("quote validity:", results["evaluation"]["quote_validity"])
    print("last progress:", messages[-1])


if __name__ == "__main__":
    main()
