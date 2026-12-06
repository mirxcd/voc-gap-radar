"""Build the precomputed demo result used by the Streamlit app.

The demo uses the synthetic sample and its oracle theme labels. It is a
presentation fallback, not a substitute for running the live pipeline on real
data. The UI labels this clearly.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import (
    build_report,
    compute_gaps,
    compute_overview,
    evaluate_results,
    load_reviews,
    quote_is_valid,
    theme_stats_from_extractions,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "demo_results.json"


def oracle_extractions(df: pd.DataFrame) -> list[dict]:
    extractions: list[dict] = []
    for row in df.itertuples():
        rating = row.rating if pd.notna(row.rating) else 3
        severity = max(1, min(5, 6 - int(round(rating))))
        extraction = {
            "review_id": row.review_id,
            "pain_points": [],
            "delights": [],
        }
        if row.true_sentiment == "pain":
            extraction["pain_points"] = [
                {
                    "theme": row.true_theme,
                    "detail": row.body,
                    "severity": severity,
                    "quote": row.body,
                }
            ]
        elif row.true_sentiment == "delight":
            extraction["delights"] = [
                {
                    "theme": row.true_theme,
                    "detail": row.body,
                    "quote": row.body,
                }
            ]
        extractions.append(extraction)
    return extractions


def pick_evidence(
    df: pd.DataFrame, theme: str, product_id: str, sentiment: str, limit: int = 2
) -> list[dict]:
    subset = df[
        (df["true_theme"] == theme)
        & (df["product_id"] == product_id)
        & (df["true_sentiment"] == sentiment)
    ].head(limit)
    return [
        {
            "review_id": row.review_id,
            "quote": row.body,
            "product": row.product_name,
            "why": "",
        }
        for row in subset.itertuples()
    ]


def build_opportunities(df: pd.DataFrame) -> list[dict]:
    blending_our = pick_evidence(df, "blending_power", "A", "pain", 2)
    for item in blending_our:
        item["why"] = "FreshGo 用户明确抱怨冷冻水果/冰块打不碎，属于核心性能问题。"
    blending_comp = pick_evidence(df, "blending_power", "B", "delight", 2)
    for item in blending_comp:
        item["why"] = "竞品 BlendGo 2 用户明确表扬碎冰和冷冻水果能力，证明这是可实现的卖点。"

    leakage_our = pick_evidence(df, "leakage", "A", "delight", 2)
    for item in leakage_our:
        item["why"] = "FreshGo 用户把‘不漏’作为携带场景的关键满意点。"
    cleaning_our = pick_evidence(df, "cleaning", "A", "delight", 1)
    for item in cleaning_our:
        item["why"] = "易清洗是办公室/通勤场景的高频满意点。"
    leakage_comp = pick_evidence(df, "leakage", "C", "pain", 2)
    for item in leakage_comp:
        item["why"] = "竞品 JuiceMate 用户集中抱怨漏水，说明这是未被满足的需求。"
    cleaning_comp = pick_evidence(df, "cleaning", "C", "pain", 1)
    for item in cleaning_comp:
        item["why"] = "竞品用户抱怨清洗麻烦，进一步支持‘易清洗’的差异化价值。"

    noise_a = pick_evidence(df, "noise", "A", "pain", 1)
    noise_b = pick_evidence(df, "noise", "B", "pain", 1)
    noise_c = pick_evidence(df, "noise", "C", "pain", 1)
    for item in noise_a + noise_b + noise_c:
        item["why"] = "三个产品都有噪音抱怨，说明这是品类级痛点。"

    return [
        {
            "title": "把“碎冰/冷冻水果”做成第一卖点",
            "type": "catch_up",
            "confidence": "high",
            "target_user": "健身/办公室人群，习惯用冷冻水果或蛋白粉做代餐",
            "insight": (
                "竞品 BlendGo 2 在碎冰和冷冻水果上被高频表扬，而 FreshGo 的差评集中在"
                "“打不碎”。这不是价格问题，而是核心性能问题。"
            ),
            "solution": (
                "升级电机扭矩和刀头，增加“冷冻水果/碎冰”模式；详情页用对比视频证明，"
                "而不是只写参数。"
            ),
            "evidence": blending_our + blending_comp,
            "risks": [
                "电机和刀头升级会带来成本上升。",
                "更强动力可能让噪音变大，需要同步做减震。",
                "需要验证用户是否愿意为碎冰能力支付溢价。",
            ],
            "validation_plan": (
                "先做 5 个目标用户访谈，再做两版详情页 A/B 测试；"
                "指标为加购率、退货率和差评关键词变化。"
            ),
        },
        {
            "title": "把“防漏 + 易清洗”做成差异化卖点",
            "type": "advantage",
            "confidence": "high",
            "target_user": "通勤/办公室/健身房用户，需要把榨汁机放进背包或健身包",
            "insight": (
                "竞品 JuiceMate 的差评集中在漏水和清洗；FreshGo 在这两点被好评。"
                "这说明“随身携带不翻车”是一个可守住的差异化位置。"
            ),
            "solution": (
                "强化密封圈和杯盖结构，附赠清洁刷；详情页突出“放包里不漏、30 秒冲洗”，"
                "并用真实通勤场景演示。"
            ),
            "evidence": leakage_our + cleaning_our + leakage_comp + cleaning_comp,
            "risks": [
                "密封圈会老化，需要做长期寿命测试。",
                "易清洗是低门槛卖点，竞品可能快速跟进。",
                "需要确认“不漏”在不同杯型和使用角度下都成立。",
            ],
            "validation_plan": (
                "招募 100 个用户做 2 周携带测试，记录漏水投诉和清洗耗时；"
                "对比退货原因中“漏水/难清洗”的占比。"
            ),
        },
        {
            "title": "做一个“办公室静音”版本",
            "type": "industry_gap",
            "confidence": "medium",
            "target_user": "办公室、共享空间和对噪音敏感的用户",
            "insight": (
                "三个产品都有噪音抱怨；用户愿意为静音多付 20%，这是一个高价值机会。"
            ),
            "solution": (
                "增加隔音罩/减震结构，提供“静音模式”；在详情页用分贝仪对比演示。"
            ),
            "evidence": noise_a + noise_b + noise_c,
            "risks": [
                "静音结构可能牺牲搅拌功率。",
                "会增加体积和重量，影响便携性。",
                "“愿意多付 20%”目前没有数据支持，不能直接写进结论。",
            ],
            "validation_plan": (
                "先做价格敏感度测试（Van Westendorp）和 5 个办公室用户访谈；"
                "确认付费意愿后，再投入硬件开模。"
            ),
        },
    ]


def main() -> None:
    df = load_reviews(DATA / "sample_reviews.csv")
    extractions = oracle_extractions(df)
    theme_stats, theme_summary = theme_stats_from_extractions(df, extractions)
    gaps = compute_gaps(theme_stats, "A")
    opportunities = build_opportunities(df)
    bodies = df.set_index("review_id")["body"].to_dict()
    for opportunity in opportunities:
        for evidence in opportunity.get("evidence", []):
            rid = str(evidence.get("review_id", ""))
            evidence["quote_valid"] = rid in bodies and quote_is_valid(
                str(evidence.get("quote", "")), bodies[rid]
            )
    checks = [
        {
            "title": "把“碎冰/冷冻水果”做成第一卖点",
            "status": "supported",
            "issues": [],
            "suggested_fix": "",
        },
        {
            "title": "把“防漏 + 易清洗”做成差异化卖点",
            "status": "supported",
            "issues": [],
            "suggested_fix": "",
        },
        {
            "title": "做一个“办公室静音”版本",
            "status": "weak",
            "issues": [
                "“用户愿意为静音多付 20%”没有数据支持。",
                "噪音抱怨只有 14 条，不能代表整个品类。",
            ],
            "suggested_fix": (
                "删除具体溢价结论，改为“需要验证付费意愿”；"
                "先做价格敏感度测试和更大样本的评论分析。"
            ),
        },
    ]
    evaluation = evaluate_results(df, extractions, opportunities, checks)
    evaluation["note"] = (
        "演示模式使用合成评论和 oracle 主题标签；引用准确率由程序逐条校验。"
        "切换到实时模式并配置 API Key 后，可在 57 条 gold set 上计算主题召回率。"
    )

    results = {
        "meta": {
            "mode": "demo",
            "data_source": "120 条合成评论（模拟 Amazon 评论结构，仅用于演示）",
            "our_product": "FreshGo 便携榨汁机",
            "generated_at": date.today().isoformat(),
        },
        "overview": compute_overview(df),
        "theme_stats": theme_stats,
        "theme_summary": theme_summary,
        "gaps": gaps,
        "opportunities": opportunities,
        "critic": checks,
        "evaluation": evaluation,
    }
    results["report_markdown"] = build_report(results)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote demo results to {OUT}")
    print(f"Opportunities: {len(opportunities)}")
    print(f"Gaps: {len(gaps)}")


if __name__ == "__main__":
    main()
