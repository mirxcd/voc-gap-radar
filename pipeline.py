from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

import pandas as pd
from openai import OpenAI

from core import (
    build_report,
    compute_gaps,
    compute_overview,
    evaluate_results,
    quote_is_valid,
    theme_stats_from_extractions,
)
from prompts import (
    CRITIC_SYSTEM,
    CRITIC_USER_TEMPLATE,
    EXTRACT_SYSTEM,
    EXTRACT_USER_TEMPLATE,
    OPPORTUNITY_SYSTEM,
    OPPORTUNITY_USER_TEMPLATE,
)

Progress = Callable[[int, str], None]


def parse_json(text: str) -> dict[str, Any]:
    cleaned = str(text).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def chat_json(self, system: str, user: str, max_tokens: int = 4000) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                kwargs = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.2,
                    "max_tokens": max_tokens,
                }
                try:
                    response = self.client.chat.completions.create(
                        **kwargs, response_format={"type": "json_object"}
                    )
                except Exception:
                    response = self.client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content or ""
                return parse_json(content)
            except Exception as exc:  # noqa: BLE001 - surfaced to the UI
                last_error = exc
                if attempt < 2:
                    time.sleep(1 + attempt * 2)
        raise RuntimeError(f"LLM 调用失败：{last_error}") from last_error


def _reviews_json(df: pd.DataFrame) -> str:
    records = []
    for row in df.itertuples():
        records.append(
            {
                "review_id": row.review_id,
                "product_name": row.product_name,
                "rating": None if pd.isna(row.rating) else int(row.rating),
                "title": row.title,
                "body": row.body,
            }
        )
    return json.dumps(records, ensure_ascii=False, indent=2)


def extract_reviews(
    llm: LLMClient,
    df: pd.DataFrame,
    batch_size: int = 8,
    progress: Progress | None = None,
) -> list[dict[str, Any]]:
    extractions: list[dict[str, Any]] = []
    total = len(df)
    for start in range(0, total, batch_size):
        batch = df.iloc[start : start + batch_size]
        user = EXTRACT_USER_TEMPLATE.replace("{{REVIEWS}}", _reviews_json(batch))
        result = llm.chat_json(EXTRACT_SYSTEM, user, max_tokens=5000)
        items = result.get("reviews")
        if not isinstance(items, list):
            raise RuntimeError("提取结果格式不正确：缺少 reviews 数组")

        by_id = {
            str(item.get("review_id", "")).strip(): item
            for item in items
            if isinstance(item, dict)
        }
        for row in batch.itertuples():
            item = by_id.get(str(row.review_id))
            if item is None:
                item = {"review_id": row.review_id, "pain_points": [], "delights": []}
            item["review_id"] = str(row.review_id)
            item["pain_points"] = item.get("pain_points") or []
            item["delights"] = item.get("delights") or []
            extractions.append(item)

        if progress:
            progress(min(start + len(batch), total), f"已提取 {min(start + len(batch), total)}/{total} 条评论")
    return extractions


def _gap_context(
    gaps: list[dict[str, Any]], theme_stats: list[dict[str, Any]], max_gaps: int = 5
) -> tuple[str, str]:
    stats_by_theme: dict[str, list[dict[str, Any]]] = {}
    for stat in theme_stats:
        stats_by_theme.setdefault(stat["theme"], []).append(stat)

    gap_lines: list[str] = []
    evidence_lines: list[str] = []
    for gap in gaps[:max_gaps]:
        gap_lines.append(
            f"- {gap['label']} ({gap['theme']}): 类型={gap['type']}, 分数={gap['score']}, "
            f"置信度={gap['confidence']}。{gap['summary']}"
        )
        for stat in stats_by_theme.get(gap["theme"], []):
            for quote in stat.get("quotes", [])[:2]:
                evidence_lines.append(
                    f"- [{stat['product_name']} / {quote['review_id']} / {quote['kind']}] "
                    f"{quote['quote']}"
                )
    return "\n".join(gap_lines), "\n".join(evidence_lines)


def generate_opportunities(
    llm: LLMClient,
    gaps: list[dict[str, Any]],
    theme_stats: list[dict[str, Any]],
    our_product_name: str,
) -> list[dict[str, Any]]:
    if not gaps:
        return []
    gaps_text, evidence_text = _gap_context(gaps, theme_stats)
    user = (
        OPPORTUNITY_USER_TEMPLATE.replace("{{OUR_PRODUCT}}", our_product_name)
        .replace("{{GAPS}}", gaps_text)
        .replace("{{EVIDENCE}}", evidence_text)
    )
    result = llm.chat_json(OPPORTUNITY_SYSTEM, user, max_tokens=5000)
    opportunities = result.get("opportunities")
    if not isinstance(opportunities, list):
        raise RuntimeError("机会生成结果格式不正确：缺少 opportunities 数组")

    normalized: list[dict[str, Any]] = []
    for item in opportunities[:3]:
        if not isinstance(item, dict):
            continue
        item["title"] = str(item.get("title", "")).strip()
        item["type"] = str(item.get("type", "watch"))
        item["confidence"] = str(item.get("confidence", "medium"))
        item["target_user"] = str(item.get("target_user", "")).strip()
        item["insight"] = str(item.get("insight", "")).strip()
        item["solution"] = str(item.get("solution", "")).strip()
        item["evidence"] = item.get("evidence") or []
        item["risks"] = item.get("risks") or []
        item["validation_plan"] = str(item.get("validation_plan", "")).strip()
        normalized.append(item)
    return normalized


def critic_check(
    llm: LLMClient,
    opportunities: list[dict[str, Any]],
    df: pd.DataFrame,
) -> list[dict[str, Any]]:
    if not opportunities:
        return []

    opportunities_json = json.dumps(
        [
            {
                "title": item.get("title"),
                "insight": item.get("insight"),
                "solution": item.get("solution"),
                "evidence": item.get("evidence"),
            }
            for item in opportunities
        ],
        ensure_ascii=False,
        indent=2,
    )

    referenced_ids = [
        str(evidence.get("review_id", ""))
        for opportunity in opportunities
        for evidence in opportunity.get("evidence", [])
        if isinstance(evidence, dict)
    ]
    bodies = df.set_index("review_id")["body"].to_dict()
    review_records = [
        {"review_id": rid, "body": bodies.get(rid, "")}
        for rid in dict.fromkeys(referenced_ids)
        if rid in bodies
    ]
    reviews_json = json.dumps(review_records, ensure_ascii=False, indent=2)
    user = CRITIC_USER_TEMPLATE.replace("{{OPPORTUNITIES}}", opportunities_json).replace(
        "{{REVIEWS}}", reviews_json
    )
    result = llm.chat_json(CRITIC_SYSTEM, user, max_tokens=4000)
    raw_checks = result.get("checks")
    checks = raw_checks if isinstance(raw_checks, list) else []
    by_title = {
        str(check.get("title", "")).strip(): check
        for check in checks
        if isinstance(check, dict)
    }

    merged: list[dict[str, Any]] = []
    for opportunity in opportunities:
        title = str(opportunity.get("title", "")).strip()
        check = by_title.get(title)
        if check is None:
            check = {
                "title": title,
                "status": "weak",
                "issues": ["Critic 未返回该机会的检查结果。"],
                "suggested_fix": "人工复核。",
            }
        check["title"] = title
        check["issues"] = check.get("issues") or []
        check["status"] = str(check.get("status", "weak"))

        invalid: list[str] = []
        for evidence in opportunity.get("evidence", []):
            if not isinstance(evidence, dict):
                continue
            rid = str(evidence.get("review_id", ""))
            quote = str(evidence.get("quote", ""))
            valid = rid in bodies and quote_is_valid(quote, bodies[rid])
            evidence["quote_valid"] = valid
            if not valid:
                invalid.append(rid or "未知 review_id")
        if invalid and check["status"] == "supported":
            check["status"] = "weak"
            check["issues"].append(f"以下引用未在原文中找到：{', '.join(sorted(set(invalid)))}")
        merged.append(check)
    return merged


def load_gold_set(df: pd.DataFrame) -> pd.DataFrame | None:
    # The included gold set is only valid for the synthetic sample. User-uploaded
    # data must not be scored against it just because the review IDs look similar.
    if "true_theme" not in df.columns or "true_sentiment" not in df.columns:
        return None
    path = Path(__file__).resolve().parent / "data" / "gold_set.csv"
    if not path.exists():
        return None
    gold = pd.read_csv(path)
    if "expected_theme" not in gold.columns:
        return None
    gold["review_id"] = gold["review_id"].astype(str)
    review_ids = df["review_id"].astype(str)
    gold = gold[gold["review_id"].isin(review_ids)]
    return gold if not gold.empty else None


def run_pipeline(
    df: pd.DataFrame,
    llm: LLMClient,
    our_product_id: str,
    our_product_name: str,
    progress: Progress | None = None,
) -> dict[str, Any]:
    def report(percent: int, message: str) -> None:
        if progress:
            progress(percent, message)

    report(5, "读取数据")
    overview = compute_overview(df)

    report(10, "提取评论中的场景、痛点和满意点")
    extractions = extract_reviews(
        llm,
        df,
        batch_size=8,
        progress=lambda done, message: report(10 + int(45 * done / max(len(df), 1)), message),
    )

    report(60, "聚合主题")
    theme_stats, theme_summary = theme_stats_from_extractions(df, extractions)

    report(65, "计算竞品差距")
    gaps = compute_gaps(theme_stats, our_product_id)

    report(72, "生成产品机会假设")
    opportunities = generate_opportunities(llm, gaps, theme_stats, our_product_name)

    report(86, "审查证据与过度推断")
    checks = critic_check(llm, opportunities, df)

    report(94, "计算评估指标")
    gold = load_gold_set(df)
    evaluation = evaluate_results(df, extractions, opportunities, checks, gold)

    results = {
        "meta": {
            "mode": "live",
            "data_source": "用户上传的评论数据",
            "our_product": our_product_name,
            "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
            "model": llm.model,
        },
        "overview": overview,
        "theme_stats": theme_stats,
        "theme_summary": theme_summary,
        "gaps": gaps,
        "opportunities": opportunities,
        "critic": checks,
        "evaluation": evaluation,
    }
    results["report_markdown"] = build_report(results)
    report(100, "完成")
    return results
