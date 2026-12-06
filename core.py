from __future__ import annotations

import re
from collections import defaultdict
from difflib import SequenceMatcher
from typing import Any

import pandas as pd

THEMES = {
    "blending_power": "搅拌/碎冰能力",
    "battery_life": "续航/电池",
    "leakage": "漏水/密封",
    "cleaning": "清洗难度",
    "noise": "噪音",
    "portability": "便携性",
    "capacity": "容量",
    "charging": "充电体验",
    "durability": "耐用性/质量",
    "customer_service": "客服/售后",
    "design": "外观/颜值",
    "price_value": "性价比",
    "other": "其他",
}

GAP_TYPE_LABELS = {
    "catch_up": "追赶机会",
    "advantage": "差异化优势",
    "industry_gap": "行业机会",
    "watch": "观察",
}

CONFIDENCE_LABELS = {"high": "高", "medium": "中", "low": "低"}

COLUMN_ALIASES = {
    "review_id": ["review_id", "reviewid", "id", "评论id", "评论编号"],
    "product_id": ["product_id", "productid", "sku", "产品id", "商品id"],
    "product_name": ["product_name", "product", "产品", "商品", "产品名称", "商品名称"],
    "asin": ["asin", "父asin", "子asin"],
    "rating": ["rating", "score", "stars", "评分", "星级"],
    "title": ["title", "summary", "标题", "评论标题"],
    "body": ["body", "text", "content", "review", "review_text", "评论内容", "正文", "评论"],
    "date": ["date", "review_date", "日期", "评论日期", "时间"],
    "variant": ["variant", "color", "size", "规格", "颜色", "变体"],
    "true_theme": ["true_theme"],
    "true_sentiment": ["true_sentiment"],
}


def _find_column(df: pd.DataFrame, aliases: list[str]) -> str | None:
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for alias in aliases:
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]
    return None


def load_reviews(source: Any) -> pd.DataFrame:
    """Load a CSV from a path or file-like object and normalize its columns."""
    df = pd.read_csv(source)
    df.columns = [str(c).strip() for c in df.columns]

    rename: dict[str, str] = {}
    for standard, aliases in COLUMN_ALIASES.items():
        found = _find_column(df, aliases)
        if found is not None:
            rename[found] = standard
    df = df.rename(columns=rename)

    if "body" not in df.columns:
        raise ValueError("CSV 缺少评论正文列（body / text / content / 评论内容）")

    for column in [
        "review_id",
        "product_id",
        "product_name",
        "asin",
        "rating",
        "title",
        "date",
        "variant",
    ]:
        if column not in df.columns:
            df[column] = ""

    df["review_id"] = df["review_id"].astype(str).str.strip()
    missing_ids = df["review_id"].eq("") | df["review_id"].str.lower().eq("nan")
    df.loc[missing_ids, "review_id"] = [f"R-{i + 1:04d}" for i in range(int(missing_ids.sum()))]

    df["product_name"] = df["product_name"].astype(str).str.strip()
    empty_name = df["product_name"].isin(["", "nan", "None"])
    df.loc[empty_name, "product_name"] = df["asin"].astype(str)

    df["product_id"] = df["product_id"].astype(str).str.strip()
    empty_pid = df["product_id"].isin(["", "nan", "None"])
    df.loc[empty_pid, "product_id"] = df["product_name"]

    df["body"] = df["body"].astype(str).str.strip()
    df["title"] = df["title"].astype(str).replace("nan", "")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df = df[df["body"].ne("") & df["body"].str.lower().ne("nan")].copy()
    return df.reset_index(drop=True)


def compute_overview(df: pd.DataFrame) -> dict[str, Any]:
    products: list[dict[str, Any]] = []
    for (pid, pname), group in df.groupby(["product_id", "product_name"], dropna=False):
        ratings = group["rating"].dropna()
        dist = ratings.round().astype(int).value_counts().sort_index().to_dict()
        products.append(
            {
                "product_id": str(pid),
                "product_name": str(pname),
                "asin": str(group["asin"].iloc[0]) if "asin" in group else "",
                "review_count": int(len(group)),
                "avg_rating": round(float(ratings.mean()), 2) if len(ratings) else None,
                "rating_dist": {str(k): int(v) for k, v in dist.items()},
            }
        )
    products.sort(key=lambda x: x["product_id"])

    ratings = df["rating"].dropna()
    dates = df["date"].astype(str).replace("nan", "").str.strip()
    dates = dates[dates.str.len() >= 8]
    date_range = f"{dates.min()} ~ {dates.max()}" if len(dates) else ""

    return {
        "total_reviews": int(len(df)),
        "products": products,
        "avg_rating": round(float(ratings.mean()), 2) if len(ratings) else None,
        "low_rating_share": round(float((ratings <= 2).mean()), 3) if len(ratings) else None,
        "high_rating_share": round(float((ratings >= 4).mean()), 3) if len(ratings) else None,
        "date_range": date_range,
    }


def normalize_theme(theme: str) -> str:
    if not theme:
        return "other"
    raw = str(theme).strip()
    key = raw.lower()
    if key in THEMES:
        return key
    for candidate in THEMES:
        if candidate in key or key in candidate:
            return candidate
    for candidate, label in THEMES.items():
        if label in raw:
            return candidate
    return "other"


def extract_review_rows(extractions: list[dict[str, Any]], df: pd.DataFrame) -> pd.DataFrame:
    meta = df.set_index("review_id").to_dict("index")
    rows: list[dict[str, Any]] = []
    for extraction in extractions:
        rid = str(extraction.get("review_id", "")).strip()
        if rid not in meta:
            continue
        product = meta[rid]
        for kind, field in [("pain", "pain_points"), ("delight", "delights")]:
            items = extraction.get(field) or []
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                severity = item.get("severity")
                try:
                    severity = float(severity)
                except (TypeError, ValueError):
                    severity = None
                rows.append(
                    {
                        "review_id": rid,
                        "product_id": str(product["product_id"]),
                        "product_name": str(product["product_name"]),
                        "theme": normalize_theme(item.get("theme", "")),
                        "kind": kind,
                        "detail": str(item.get("detail", "")).strip(),
                        "quote": str(item.get("quote", "")).strip() or str(product["body"]),
                        "severity": severity,
                        "rating": product.get("rating"),
                    }
                )
    return pd.DataFrame(rows)


def theme_stats_from_extractions(
    df: pd.DataFrame, extractions: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ext_df = extract_review_rows(extractions, df)
    if ext_df.empty:
        return [], []

    review_counts = df.groupby("product_id").size().to_dict()
    stats: list[dict[str, Any]] = []
    for (theme, pid), group in ext_df.groupby(["theme", "product_id"]):
        pain = group[group["kind"] == "pain"]
        delight = group[group["kind"] == "delight"]
        total = int(review_counts.get(pid, 0))
        quotes: list[dict[str, Any]] = []
        for kind, subset in [("pain", pain), ("delight", delight)]:
            deduped = subset.drop_duplicates(subset=["review_id", "quote"]).head(3)
            for _, row in deduped.iterrows():
                quotes.append(
                    {
                        "review_id": row["review_id"],
                        "quote": row["quote"],
                        "kind": kind,
                        "detail": row["detail"],
                    }
                )
        severity_values = pain["severity"].dropna()
        stats.append(
            {
                "theme": theme,
                "label": THEMES.get(theme, theme),
                "product_id": pid,
                "product_name": str(group["product_name"].iloc[0]),
                "pain_count": int(len(pain)),
                "delight_count": int(len(delight)),
                "mentions": int(len(group)),
                "avg_severity": round(float(severity_values.mean()), 2) if len(severity_values) else None,
                "pain_rate": round(len(pain) / total, 3) if total else 0,
                "delight_rate": round(len(delight) / total, 3) if total else 0,
                "review_count": total,
                "quotes": quotes,
            }
        )

    stats.sort(key=lambda item: (item["theme"], -item["mentions"]))

    summary: list[dict[str, Any]] = []
    for theme, group in ext_df.groupby("theme"):
        summary.append(
            {
                "theme": theme,
                "label": THEMES.get(theme, theme),
                "pain_mentions": int((group["kind"] == "pain").sum()),
                "delight_mentions": int((group["kind"] == "delight").sum()),
                "total_mentions": int(len(group)),
                "products": int(group["product_id"].nunique()),
            }
        )
    summary.sort(key=lambda item: -item["total_mentions"])
    return stats, summary


def compute_gaps(
    theme_stats: list[dict[str, Any]], our_product_id: str, top_n: int = 8
) -> list[dict[str, Any]]:
    by_theme: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for stat in theme_stats:
        by_theme[stat["theme"]][stat["product_id"]] = stat

    gaps: list[dict[str, Any]] = []
    for theme, products in by_theme.items():
        if our_product_id not in products:
            continue
        our = products[our_product_id]
        competitors = [stat for pid, stat in products.items() if pid != our_product_id]
        if not competitors:
            continue

        max_competitor_delight = max(stat["delight_rate"] for stat in competitors)
        avg_competitor_delight = sum(stat["delight_rate"] for stat in competitors) / len(competitors)
        max_competitor_pain = max(stat["pain_rate"] for stat in competitors)
        avg_competitor_pain = sum(stat["pain_rate"] for stat in competitors) / len(competitors)
        total_mentions = sum(stat["mentions"] for stat in products.values())

        catch_up_score = (max_competitor_delight - our["delight_rate"]) + (
            our["pain_rate"] - avg_competitor_pain
        )
        advantage_score = (our["delight_rate"] - avg_competitor_delight) + (
            avg_competitor_pain - our["pain_rate"]
        )
        industry_score = sum(stat["pain_rate"] for stat in products.values()) / len(products)

        if max_competitor_delight >= 0.12 and our["pain_rate"] >= 0.08:
            gap_type, score = "catch_up", catch_up_score
        elif our["delight_rate"] >= 0.10 and max_competitor_pain >= 0.10:
            gap_type, score = "advantage", advantage_score
        elif min(stat["pain_rate"] for stat in products.values()) >= 0.08:
            gap_type, score = "industry_gap", industry_score
        else:
            gap_type, score = "watch", max(catch_up_score, advantage_score, industry_score)

        confidence = "high" if total_mentions >= 8 else "medium" if total_mentions >= 4 else "low"
        gaps.append(
            {
                "theme": theme,
                "label": THEMES.get(theme, theme),
                "type": gap_type,
                "score": round(float(score), 3),
                "confidence": confidence,
                "total_mentions": total_mentions,
                "our_pain_rate": our["pain_rate"],
                "our_delight_rate": our["delight_rate"],
                "max_competitor_delight_rate": round(max_competitor_delight, 3),
                "max_competitor_pain_rate": round(max_competitor_pain, 3),
                "summary": (
                    f"我们痛点率 {our['pain_rate']:.0%}，竞品最佳好评率 "
                    f"{max_competitor_delight:.0%}；竞品最高痛点率 {max_competitor_pain:.0%}，"
                    f"我们好评率 {our['delight_rate']:.0%}。"
                ),
            }
        )

    gaps.sort(key=lambda item: (-item["score"], -item["total_mentions"]))
    return gaps[:top_n]


def normalize_text(value: str) -> str:
    text = str(value)
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def quote_is_valid(quote: str, body: str) -> bool:
    quote_norm = normalize_text(quote)
    body_norm = normalize_text(body)
    if not quote_norm or not body_norm:
        return False
    if quote_norm in body_norm:
        return True
    for sentence in re.split(r"(?<=[.!?])\s+", str(body)):
        if SequenceMatcher(None, quote_norm, normalize_text(sentence)).ratio() >= 0.82:
            return True
    return False


def evaluate_results(
    df: pd.DataFrame,
    extractions: list[dict[str, Any]],
    opportunities: list[dict[str, Any]],
    checks: list[dict[str, Any]],
    gold_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    bodies = df.set_index("review_id")["body"].to_dict()
    evidence_total = 0
    evidence_valid = 0
    for opportunity in opportunities:
        for item in opportunity.get("evidence", []) or []:
            evidence_total += 1
            rid = str(item.get("review_id", ""))
            quote = str(item.get("quote", ""))
            if rid in bodies and quote_is_valid(quote, bodies[rid]):
                evidence_valid += 1

    reviewed_ids = {
        str(item.get("review_id", ""))
        for item in extractions
        if item.get("pain_points") or item.get("delights")
    }
    review_coverage = round(len(reviewed_ids) / len(df), 3) if len(df) else 0
    themes = {
        normalize_theme(item.get("theme", ""))
        for extraction in extractions
        for field in ("pain_points", "delights")
        for item in (extraction.get(field) or [])
        if isinstance(item, dict)
    }

    gold_recall = None
    if gold_df is not None and not gold_df.empty and "expected_theme" in gold_df.columns:
        expected = {
            str(row["review_id"]): normalize_theme(row["expected_theme"])
            for _, row in gold_df.iterrows()
        }
        expected = {rid: theme for rid, theme in expected.items() if rid in bodies}
        found: dict[str, set[str]] = defaultdict(set)
        for extraction in extractions:
            rid = str(extraction.get("review_id", ""))
            for field in ("pain_points", "delights"):
                for item in extraction.get(field) or []:
                    if isinstance(item, dict):
                        found[rid].add(normalize_theme(item.get("theme", "")))
        hits = [rid for rid, theme in expected.items() if theme in found.get(rid, set())]
        gold_recall = round(len(hits) / len(expected), 3) if expected else None

    flagged = sum(1 for check in checks if check.get("status") != "supported")

    return {
        "evidence_quotes": evidence_total,
        "valid_quotes": evidence_valid,
        "quote_validity": round(evidence_valid / evidence_total, 3) if evidence_total else None,
        "flagged_claims": flagged,
        "theme_coverage": len(themes),
        "review_coverage": review_coverage,
        "gold_recall": gold_recall,
        "note": "Quote validity is checked deterministically against the source review text.",
    }


def _fmt_pct(value: Any) -> str:
    if value is None:
        return "-"
    return f"{float(value):.0%}"


def build_report(results: dict[str, Any]) -> str:
    meta = results.get("meta", {})
    overview = results.get("overview", {})
    gaps = results.get("gaps", [])
    opportunities = results.get("opportunities", [])
    checks = results.get("critic", [])
    evaluation = results.get("evaluation", {})
    theme_summary = results.get("theme_summary", [])

    lines: list[str] = []
    lines.append("# VOC Gap Radar 分析报告")
    lines.append("")
    lines.append(f"- 数据来源：{meta.get('data_source', '-')}")
    lines.append(f"- 运行模式：{meta.get('mode', '-')}")
    lines.append(f"- 我们的产品：{meta.get('our_product', '-')}")
    lines.append(f"- 评论总数：{overview.get('total_reviews', '-')}")
    lines.append(f"- 平均评分：{overview.get('avg_rating', '-')}")
    lines.append(f"- 低分评论占比：{_fmt_pct(overview.get('low_rating_share'))}")
    lines.append("")

    lines.append("## 一、数据概览")
    lines.append("")
    lines.append("| 产品 | 评论数 | 平均评分 | 低分占比 |")
    lines.append("| --- | ---: | ---: | ---: |")
    for product in overview.get("products", []):
        dist = product.get("rating_dist", {})
        low = sum(v for k, v in dist.items() if int(k) <= 2)
        total = product.get("review_count", 0)
        low_share = f"{low / total:.0%}" if total else "-"
        lines.append(
            f"| {product.get('product_name', '-')} | {total} | "
            f"{product.get('avg_rating', '-')} | {low_share} |"
        )
    lines.append("")

    lines.append("## 二、高频主题")
    lines.append("")
    lines.append("| 主题 | 总提及 | 痛点提及 | 好评提及 | 涉及产品数 |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for item in theme_summary[:10]:
        lines.append(
            f"| {item.get('label', item.get('theme'))} | {item.get('total_mentions', 0)} | "
            f"{item.get('pain_mentions', 0)} | {item.get('delight_mentions', 0)} | "
            f"{item.get('products', 0)} |"
        )
    lines.append("")

    lines.append("## 三、竞品差距")
    lines.append("")
    lines.append("| 主题 | 类型 | 分数 | 置信度 | 解释 |")
    lines.append("| --- | --- | ---: | --- | --- |")
    for gap in gaps:
        lines.append(
            f"| {gap.get('label')} | {GAP_TYPE_LABELS.get(gap.get('type'), gap.get('type'))} | "
            f"{gap.get('score', '-')} | {CONFIDENCE_LABELS.get(gap.get('confidence'), '-')} | "
            f"{gap.get('summary', '')} |"
        )
    lines.append("")

    lines.append("## 四、产品机会假设")
    lines.append("")
    for index, opportunity in enumerate(opportunities, start=1):
        lines.append(f"### 机会 {index}：{opportunity.get('title', '-')}")
        lines.append("")
        lines.append(
            f"- 类型：{GAP_TYPE_LABELS.get(opportunity.get('type'), opportunity.get('type'))}"
        )
        lines.append(f"- 置信度：{CONFIDENCE_LABELS.get(opportunity.get('confidence'), '-')}")
        lines.append(f"- 目标用户：{opportunity.get('target_user', '-')}")
        lines.append(f"- 洞察：{opportunity.get('insight', '-')}")
        lines.append(f"- 方案假设：{opportunity.get('solution', '-')}")
        lines.append("")
        lines.append("**证据：**")
        lines.append("")
        for item in opportunity.get("evidence", []):
            lines.append(
                f"> “{item.get('quote', '')}”  \n"
                f"> — {item.get('product', '')} / {item.get('review_id', '')}  \n"
                f"> {item.get('why', '')}"
            )
            lines.append("")
        lines.append("**风险：**")
        for risk in opportunity.get("risks", []):
            lines.append(f"- {risk}")
        lines.append("")
        lines.append(f"**验证计划：** {opportunity.get('validation_plan', '-')}")
        lines.append("")
        check = next(
            (item for item in checks if item.get("title") == opportunity.get("title")), None
        )
        if check:
            lines.append(
                f"**证据审查：** {check.get('status', '-')} "
                f"{'；'.join(check.get('issues', []))}"
            )
            if check.get("suggested_fix"):
                lines.append(f"**修正建议：** {check.get('suggested_fix')}")
            lines.append("")

    lines.append("## 五、评估")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("| --- | ---: |")
    lines.append(f"| 证据引用数 | {evaluation.get('evidence_quotes', '-')} |")
    lines.append(f"| 有效引用数 | {evaluation.get('valid_quotes', '-')} |")
    lines.append(f"| 引用准确率 | {_fmt_pct(evaluation.get('quote_validity'))} |")
    lines.append(f"| 被标记的结论数 | {evaluation.get('flagged_claims', '-')} |")
    lines.append(f"| 覆盖主题数 | {evaluation.get('theme_coverage', '-')} |")
    lines.append(f"| 评论覆盖率 | {_fmt_pct(evaluation.get('review_coverage'))} |")
    if evaluation.get("gold_recall") is not None:
        lines.append(f"| Gold set 主题召回率 | {_fmt_pct(evaluation.get('gold_recall'))} |")
    lines.append("")
    lines.append(f"> {evaluation.get('note', '')}")
    lines.append("")

    lines.append("## 六、局限")
    lines.append("")
    lines.append("- 评论样本量有限，不能代表整个品类；结论应视为假设，而不是定论。")
    lines.append("- 评论存在自选择偏差：愿意写评论的用户不一定代表所有用户。")
    lines.append("- 主题分类是固定 taxonomy，可能遗漏新出现的需求；`other` 需要人工复盘。")
    lines.append("- LLM 可能把相关性当成因果；所有机会都需要用访谈、问卷或 A/B 测试验证。")
    lines.append("")

    lines.append("## 七、下一步")
    lines.append("")
    lines.append("1. 用真实评论数据替换演示数据，扩大到 500-1000 条。")
    lines.append("2. 对 Top 3 机会做 5 个用户访谈，验证痛点频率和付费意愿。")
    lines.append("3. 做一版落地页或详情页 A/B 测试，观察加购率和退货率。")
    lines.append("4. 把评论分析接入 ASIN 数据工具，形成持续的 VOC 监控。")
    lines.append("")
    return "\n".join(lines)
