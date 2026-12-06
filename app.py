from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from config import load_config
from core import CONFIDENCE_LABELS, GAP_TYPE_LABELS, load_reviews
from pipeline import LLMClient, run_pipeline

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

st.set_page_config(
    page_title="VOC Gap Radar",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 3rem; }
        .hero {
            padding: 26px 30px;
            border-radius: 18px;
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #2563eb 100%);
            color: #ffffff;
            margin-bottom: 18px;
        }
        .hero h1 { margin: 4px 0 8px 0; font-size: 2.35rem; letter-spacing: -0.03em; }
        .hero p { margin: 0; opacity: 0.86; font-size: 1.02rem; }
        .kicker {
            font-size: 0.74rem;
            letter-spacing: 0.16em;
            text-transform: uppercase;
            opacity: 0.72;
            font-weight: 600;
        }
        .badge {
            display: inline-block;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .badge-green { background: #dcfce7; color: #166534; }
        .badge-amber { background: #fef3c7; color: #92400e; }
        .badge-red { background: #fee2e2; color: #991b1b; }
        .badge-blue { background: #dbeafe; color: #1e40af; }
        .badge-gray { background: #f3f4f6; color: #374151; }
        .muted { color: #6b7280; font-size: 0.88rem; }
        .step {
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px;
            background: #ffffff;
            height: 100%;
        }
        .step h4 { margin: 0 0 6px 0; font-size: 1rem; }
        .step p { margin: 0; color: #4b5563; font-size: 0.9rem; }
        .quote {
            border-left: 3px solid #93c5fd;
            padding: 8px 12px;
            margin: 8px 0;
            background: #f8fafc;
            border-radius: 0 8px 8px 0;
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_demo() -> dict[str, Any]:
    path = DATA / "demo_results.json"
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_sample_df() -> pd.DataFrame:
    return load_reviews(DATA / "sample_reviews.csv")


def badge(text: str, kind: str = "gray") -> str:
    return f'<span class="badge badge-{kind}">{text}</span>'


def gap_badge(gap_type: str) -> str:
    return {
        "catch_up": badge("追赶机会", "blue"),
        "advantage": badge("差异化优势", "green"),
        "industry_gap": badge("行业机会", "amber"),
        "watch": badge("观察", "gray"),
    }.get(gap_type, badge(gap_type, "gray"))


def confidence_badge(confidence: str) -> str:
    return {
        "high": badge("置信度 高", "green"),
        "medium": badge("置信度 中", "amber"),
        "low": badge("置信度 低", "red"),
    }.get(confidence, badge(confidence, "gray"))


def critic_badge(status: str) -> str:
    return {
        "supported": badge("证据充分", "green"),
        "weak": badge("证据不足", "amber"),
        "unsupported": badge("无证据支持", "red"),
    }.get(status, badge(status, "gray"))


def render_header() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="kicker">AI × Data · 产品研究原型</div>
            <h1>VOC Gap Radar</h1>
            <p>把竞品评论，变成“我们该做什么产品”的证据链。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(sample_df: pd.DataFrame) -> dict[str, Any]:
    api_key, base_url, model = load_config()
    with st.sidebar:
        st.markdown("### 运行设置")
        mode = st.radio(
            "模式",
            ["演示模式", "实时分析"],
            index=0,
            help="演示模式使用内置合成数据，不需要 API Key；实时分析会调用你配置的模型。",
        )
        live_available = bool(api_key)
        if mode == "实时分析" and not live_available:
            st.warning("未检测到 API Key。请在项目根目录创建 `.env`，填入 `LLM_API_KEY`。")
        st.caption(f"模型：{model if live_available else '未配置'}")

        uploaded = st.file_uploader(
            "上传评论 CSV",
            type=["csv"],
            help="需要包含评论正文字段；支持 body / text / content / 评论内容。",
        )

        if uploaded is not None:
            try:
                uploaded_df = load_reviews(uploaded)
            except Exception as exc:  # noqa: BLE001
                st.error(f"CSV 读取失败：{exc}")
                uploaded_df = None
        else:
            uploaded_df = None

        df = uploaded_df if uploaded_df is not None else sample_df

        if mode == "演示模式":
            our_pid, our_name = "A", "FreshGo 便携榨汁机"
            st.selectbox("我们的产品", [f"{our_name} ({our_pid})"], disabled=True)
        else:
            products = df[["product_id", "product_name"]].drop_duplicates().sort_values("product_id")
            options = {
                f"{row.product_name} ({row.product_id})": (row.product_id, row.product_name)
                for row in products.itertuples()
            }
            selected = st.selectbox("我们的产品", list(options.keys()))
            our_pid, our_name = options[selected]

        run = st.button("开始分析", type="primary", width="stretch")
        saved_path = DATA / "my_results.json"
        if saved_path.exists():
            if st.button("加载上次分析结果", width="stretch"):
                st.session_state["results"] = json.loads(saved_path.read_text(encoding="utf-8"))
                my_csv = DATA / "my_reviews.csv"
                st.session_state["df"] = load_reviews(my_csv) if my_csv.exists() else df
                st.rerun()
        st.caption("演示模式固定使用 FreshGo 作为“我们的产品”。")
        st.divider()
        st.markdown("**数据格式**")
        st.code("review_id, product_name, rating, title, body", language="text")
        st.caption("可选：asin、date、variant。产品数建议 2-4 个，每个 50 条以上。")

    return {
        "mode": mode,
        "df": df,
        "uploaded_df": uploaded_df,
        "our_pid": our_pid,
        "our_name": our_name,
        "run": run,
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
    }


def render_landing(sample_df: pd.DataFrame) -> None:
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown("## 为什么做这个")
        st.markdown(
            "卖家不缺评论，也不缺“评论摘要”。真正难回答的是：**竞品被夸的哪些点，是我们没满足的？**"
            " 这个原型把评论拆成场景、痛点和满意点，再对齐到产品维度，最后输出带证据的机会假设。"
        )
        st.markdown(
            "它不是一个万能聊天机器人，而是一个**有证据约束的 agentic workflow**："
            "结构化提取 → 主题聚合 → 差距计算 → 机会生成 → 证据审查。"
        )
        if st.button("查看示例分析", type="primary"):
            st.session_state["results"] = load_demo()
            st.session_state["df"] = sample_df
            st.rerun()

    with right:
        st.markdown("## 3 步跑通")
        st.markdown(
            '<div class="step"><h4>1. 准备评论</h4><p>上传 CSV，或直接用内置样例。'
            "建议 2-4 个产品、每个 50 条以上评论。</p></div>",
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(
            '<div class="step"><h4>2. 选择“我们的产品”</h4><p>Agent 会以它为基准，'
            "对比竞品的痛点率和好评率。</p></div>",
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(
            '<div class="step"><h4>3. 看机会 + 证据</h4><p>每个机会都带原文引用、'
            "风险、验证计划，以及 Critic 的证据审查结果。</p></div>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("## 样例数据预览")
    preview_cols = [
        c for c in ["review_id", "product_name", "rating", "title", "body"] if c in sample_df.columns
    ]
    st.dataframe(sample_df[preview_cols].head(8), width="stretch", hide_index=True)
    st.caption(
        "当前内置数据是 120 条合成评论，仅用于演示流程；面试时建议替换成真实评论，并在报告中标注数据来源。"
    )


def render_kpis(results: dict[str, Any]) -> None:
    overview = results["overview"]
    products = overview.get("products", [])
    theme_summary = results.get("theme_summary", [])
    opportunities = results.get("opportunities", [])
    cols = st.columns(5)
    cols[0].metric("评论总数", overview.get("total_reviews", 0))
    cols[1].metric("产品数", len(products))
    cols[2].metric("平均评分", overview.get("avg_rating", "-"))
    cols[3].metric("识别主题", len(theme_summary))
    cols[4].metric("机会假设", len(opportunities))

    meta = results.get("meta", {})
    mode_label = "演示模式" if meta.get("mode") == "demo" else "实时分析"
    st.markdown(
        f'{badge(mode_label, "amber" if meta.get("mode") == "demo" else "green")} '
        f'<span class="muted">数据来源：{meta.get("data_source", "-")} · '
        f'我们的产品：{meta.get("our_product", "-")}</span>',
        unsafe_allow_html=True,
    )


def render_overview(results: dict[str, Any]) -> None:
    overview = results["overview"]
    products = overview.get("products", [])

    rows = []
    for product in products:
        dist = product.get("rating_dist", {})
        low = sum(value for key, value in dist.items() if int(key) <= 2)
        total = product.get("review_count", 0)
        rows.append(
            {
                "产品": product.get("product_name"),
                "评论数": total,
                "平均评分": product.get("avg_rating"),
                "低分占比": f"{low / total:.0%}" if total else "-",
            }
        )
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    rating_rows = []
    for product in products:
        for rating, count in product.get("rating_dist", {}).items():
            rating_rows.append(
                {
                    "product": product.get("product_name"),
                    "rating": f"{rating}★",
                    "count": count,
                }
            )
    if rating_rows:
        chart = (
            alt.Chart(pd.DataFrame(rating_rows))
            .mark_bar()
            .encode(
                x=alt.X("rating:O", title="星级", sort=["1★", "2★", "3★", "4★", "5★"]),
                y=alt.Y("count:Q", title="评论数", stack="zero"),
                color=alt.Color("product:N", title="产品"),
                tooltip=["product", "rating", "count"],
            )
            .properties(height=320)
        )
        st.altair_chart(chart, width="stretch")

    low_share = overview.get("low_rating_share")
    low_text = f"{low_share:.0%}" if low_share is not None else "-"
    st.caption(
        f"评论时间范围：{overview.get('date_range') or '未提供'} · 低分评论占比：{low_text}"
    )


def render_themes(results: dict[str, Any]) -> None:
    theme_summary = results.get("theme_summary", [])
    theme_stats = results.get("theme_stats", [])
    if not theme_summary:
        st.info("没有识别到主题。")
        return

    summary_df = pd.DataFrame(
        [
            {
                "主题": item["label"],
                "总提及": item["total_mentions"],
                "痛点": item["pain_mentions"],
                "好评": item["delight_mentions"],
                "涉及产品数": item["products"],
            }
            for item in theme_summary
        ]
    )
    st.dataframe(summary_df, width="stretch", hide_index=True)

    chart_data = pd.DataFrame(
        [
            {"theme": item["label"], "痛点": item["pain_mentions"], "好评": item["delight_mentions"]}
            for item in theme_summary[:10]
        ]
    ).melt(id_vars="theme", var_name="kind", value_name="count")
    chart = (
        alt.Chart(chart_data)
        .mark_bar()
        .encode(
            y=alt.Y("theme:N", title="主题", sort="-x"),
            x=alt.X("count:Q", title="提及次数", stack="zero"),
            color=alt.Color(
                "kind:N",
                title="类型",
                scale=alt.Scale(domain=["痛点", "好评"], range=["#f87171", "#4ade80"]),
            ),
            tooltip=["theme", "kind", "count"],
        )
        .properties(height=360)
    )
    st.altair_chart(chart, width="stretch")

    st.markdown("### 按主题看原文")
    options = {item["label"]: item["theme"] for item in theme_summary}
    selected_label = st.selectbox("选择主题", list(options.keys()))
    selected_theme = options[selected_label]
    product_names = sorted({stat["product_name"] for stat in theme_stats})
    columns = st.columns(min(3, max(1, len(product_names))))
    for index, product_name in enumerate(product_names):
        stats = [
            stat
            for stat in theme_stats
            if stat["theme"] == selected_theme and stat["product_name"] == product_name
        ]
        with columns[index % len(columns)]:
            st.markdown(f"**{product_name}**")
            if not stats:
                st.caption("没有提及")
                continue
            stat = stats[0]
            st.caption(
                f"痛点 {stat['pain_count']} · 好评 {stat['delight_count']} · "
                f"平均严重度 {stat.get('avg_severity') or '-'}"
            )
            for quote in stat.get("quotes", [])[:3]:
                kind = "痛点" if quote["kind"] == "pain" else "好评"
                st.markdown(
                    f'<div class="quote"><b>{kind}</b> · {quote["review_id"]}<br>{quote["quote"]}</div>',
                    unsafe_allow_html=True,
                )


def render_gaps(results: dict[str, Any]) -> None:
    gaps = results.get("gaps", [])
    theme_stats = results.get("theme_stats", [])
    if not gaps:
        st.info("没有计算到差距。")
        return

    gap_df = pd.DataFrame(
        [
            {
                "主题": gap["label"],
                "类型": GAP_TYPE_LABELS.get(gap["type"], gap["type"]),
                "分数": gap["score"],
                "置信度": CONFIDENCE_LABELS.get(gap["confidence"], gap["confidence"]),
                "解释": gap["summary"],
            }
            for gap in gaps
        ]
    )
    st.dataframe(gap_df, width="stretch", hide_index=True)

    heat_rows = []
    for stat in theme_stats:
        heat_rows.append(
            {
                "theme": stat["label"],
                "product": stat["product_name"],
                "net_score": stat["delight_rate"] - stat["pain_rate"],
            }
        )
    if heat_rows:
        heat_df = pd.DataFrame(heat_rows)
        heat = (
            alt.Chart(heat_df)
            .mark_rect(cornerRadius=4)
            .encode(
                x=alt.X("product:N", title="产品"),
                y=alt.Y("theme:N", title="主题"),
                color=alt.Color(
                    "net_score:Q",
                    title="好评率 - 痛点率",
                    scale=alt.Scale(domain=[-0.5, 0.5], scheme="redyellowgreen"),
                ),
                tooltip=["product", "theme", alt.Tooltip("net_score:Q", format=".0%")],
            )
            .properties(height=420)
        )
        st.altair_chart(heat, width="stretch")
        st.caption("绿色表示该产品在这个主题上“好评多于痛点”，红色相反；适合快速找差距，不替代统计检验。")

    st.markdown("### 怎么读")
    st.markdown(
        f'{gap_badge("catch_up")} 竞品被夸、我们被骂或缺失，优先补短板。  \n'
        f'{gap_badge("advantage")} 我们被夸、竞品被骂，适合做成差异化卖点。  \n'
        f'{gap_badge("industry_gap")} 所有产品都被骂，可能是品类级机会，但难度和验证成本更高。',
        unsafe_allow_html=True,
    )


def render_opportunities(results: dict[str, Any]) -> None:
    opportunities = results.get("opportunities", [])
    checks = {check["title"]: check for check in results.get("critic", [])}
    if not opportunities:
        st.info("没有生成机会假设。")
        return

    for index, opportunity in enumerate(opportunities, start=1):
        with st.container(border=True):
            left, middle, right = st.columns([0.62, 0.19, 0.19])
            left.markdown(f"### 机会 {index}：{opportunity['title']}")
            middle.markdown(gap_badge(opportunity.get("type", "watch")), unsafe_allow_html=True)
            right.markdown(confidence_badge(opportunity.get("confidence", "medium")), unsafe_allow_html=True)

            st.markdown(f"**目标用户**：{opportunity.get('target_user', '-')}")
            st.markdown(f"**洞察**：{opportunity.get('insight', '-')}")
            st.markdown(f"**方案假设**：{opportunity.get('solution', '-')}")

            st.markdown("**证据**")
            for evidence in opportunity.get("evidence", []):
                valid = evidence.get("quote_valid", True)
                mark = "✅ 原文可验证" if valid else "⚠️ 原文未找到"
                st.markdown(
                    f'<div class="quote">“{evidence.get("quote", "")}”<br>'
                    f'<span class="muted">— {evidence.get("product", "")} / '
                    f'{evidence.get("review_id", "")} · {mark}</span><br>'
                    f'{evidence.get("why", "")}</div>',
                    unsafe_allow_html=True,
                )

            risk_col, plan_col = st.columns(2)
            with risk_col:
                st.markdown("**风险**")
                for risk in opportunity.get("risks", []):
                    st.markdown(f"- {risk}")
            with plan_col:
                st.markdown("**验证计划**")
                st.markdown(opportunity.get("validation_plan", "-"))

            check = checks.get(opportunity["title"])
            if check:
                st.markdown(
                    f"**证据审查**：{critic_badge(check.get('status', 'weak'))}",
                    unsafe_allow_html=True,
                )
                for issue in check.get("issues", []):
                    st.warning(issue)
                if check.get("suggested_fix"):
                    st.info(f"修正建议：{check['suggested_fix']}")


def render_evaluation(results: dict[str, Any]) -> None:
    evaluation = results.get("evaluation", {})
    meta = results.get("meta", {})
    cols = st.columns(4)
    cols[0].metric("证据引用", evaluation.get("evidence_quotes", 0))
    cols[1].metric(
        "引用准确率",
        f"{evaluation.get('quote_validity', 0):.0%}" if evaluation.get("quote_validity") is not None else "-",
    )
    cols[2].metric("被标记结论", evaluation.get("flagged_claims", 0))
    recall = evaluation.get("gold_recall")
    cols[3].metric("Gold set 召回率", f"{recall:.0%}" if recall is not None else "未运行")

    st.caption(evaluation.get("note", ""))

    with st.expander("评估方法"):
        st.markdown(
            "- **引用校验**：程序逐条检查机会中的 quote 是否出现在对应评论原文中；改写或编造的引用会被标记。\n"
            "- **Gold set**：`data/gold_set.csv` 是人工标注的评论主题；实时模式会计算主题召回率。\n"
            "- **Critic**：额外调用一次模型，专门检查“相关性当因果”“个别用户当整体”“无依据的定价结论”等问题。\n"
            "- **Baseline**：可运行 `python evaluate.py`，对比“单次 prompt 总结”和多步 Agent 的差异。\n"
            "- **用户价值**：最终应补 3-5 个卖家/产品经理的可用性评分，而不是只看模型指标。"
        )

    if meta.get("mode") == "demo":
        st.warning(
            "当前是演示模式：数据是合成的，指标只用于展示评估方法。面试时请替换成真实评论，并明确说明样本量和局限。"
        )


def render_raw(df: pd.DataFrame, results: dict[str, Any]) -> None:
    display_cols = [column for column in df.columns if not column.startswith("true_")]
    st.dataframe(df[display_cols], width="stretch", hide_index=True)
    st.download_button(
        "下载原始数据",
        data=df[display_cols].to_csv(index=False).encode("utf-8-sig"),
        file_name="reviews.csv",
        mime="text/csv",
    )
    st.download_button(
        "下载 Markdown 报告",
        data=results.get("report_markdown", "").encode("utf-8"),
        file_name="voc_gap_report.md",
        mime="text/markdown",
    )


def render_results(results: dict[str, Any], df: pd.DataFrame) -> None:
    render_kpis(results)
    st.divider()
    tabs = st.tabs(["数据概览", "痛点地图", "差距矩阵", "机会卡片", "评估", "原始数据"])
    with tabs[0]:
        render_overview(results)
    with tabs[1]:
        render_themes(results)
    with tabs[2]:
        render_gaps(results)
    with tabs[3]:
        render_opportunities(results)
    with tabs[4]:
        render_evaluation(results)
    with tabs[5]:
        render_raw(df, results)


def main() -> None:
    inject_css()
    render_header()
    sample_df = load_sample_df()
    controls = render_sidebar(sample_df)

    if controls["run"]:
        if controls["mode"] == "演示模式":
            if controls["uploaded_df"] is not None:
                st.info("演示模式使用内置样例；要分析上传的数据，请切换到“实时分析”。")
            st.session_state["results"] = load_demo()
            st.session_state["df"] = sample_df
            st.rerun()
        else:
            if not controls["api_key"]:
                st.error("未配置 API Key。请在项目根目录创建 `.env`，填入 `LLM_API_KEY` 后重试。")
            else:
                df = controls["df"]
                try:
                    with st.status("Agent 正在分析评论...", expanded=True) as status:
                        progress_bar = st.progress(0)

                        def progress(percent: int, message: str) -> None:
                            progress_bar.progress(min(max(percent, 0), 100))
                            status.write(message)

                        llm = LLMClient(
                            controls["api_key"],
                            controls["base_url"],
                            controls["model"],
                        )
                        results = run_pipeline(
                            df,
                            llm,
                            controls["our_pid"],
                            controls["our_name"],
                            progress=progress,
                        )
                        status.update(label="分析完成", state="complete")
                    st.session_state["results"] = results
                    st.session_state["df"] = df
                except Exception as exc:  # noqa: BLE001
                    st.error(f"分析失败：{exc}")
                    st.info("可以先用演示模式查看完整效果；实时分析请检查 API Key、Base URL、模型名和网络。")

    results = st.session_state.get("results")
    df = st.session_state.get("df", sample_df)
    if results is None:
        render_landing(sample_df)
    else:
        render_results(results, df)


if __name__ == "__main__":
    main()
