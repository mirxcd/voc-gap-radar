# 项目代码清单

## 快速运行

```powershell
cd "$HOME\Desktop\voc-gap-radar"
.\run.bat
```

浏览器打开 `http://localhost:8501`。

- **演示模式**：不需要 API Key，使用内置合成样例和预计算结果
- **实时分析**：需要 `.env` 里的 DeepSeek/OpenAI Key
- **加载上次分析结果**：直接看 15 条真实评论 pilot，不调用 API

---

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `app.py` | Streamlit Web UI，6 个 Tab |
| `core.py` | 数据清洗、主题聚合、差距计算、引用校验、报告生成 |
| `pipeline.py` | LLM 提取、机会生成、Critic 审查、评估 |
| `prompts.py` | 所有提示词（提取 / 机会 / Critic） |
| `config.py` | 读取 `.env`，支持 DeepSeek / OpenAI-compatible API |
| `evaluate.py` | one-shot baseline vs 完整 Agent 的评估脚本 |
| `run.bat` | 一键启动 |
| `check_key.bat` | 检查 API Key 是否可用 |
| `check_data.bat` | 检查评论 CSV 格式和样本量 |
| `open_env.bat` | 用记事本打开 `.env` |
| `open_docs.bat` | 在浏览器打开 memo / 脚本 / 报告 |
| `requirements.txt` | Python 依赖 |

---

## 数据

| 文件 | 说明 |
| --- | --- |
| `data/sample_reviews.csv` | 120 条合成评论，用于演示模式 |
| `data/gold_set.csv` | 57 条合成数据的主题标注 |
| `data/demo_results.json` | 演示模式预计算结果 |
| `data/my_reviews.csv` | 15 条真实评论 pilot |
| `data/my_results.json` | 15 条真实评论的分析结果 |
| `data/my_report.md` | 15 条真实评论的 Markdown 报告 |
| `data/reviews_template.csv` | 真实数据填写模板 |
| `data/collection_worksheet.csv` | 3 产品 × 40 行收集表 |

---

## 文档

| 文件 | 说明 |
| --- | --- |
| `README.md` | 项目说明、运行方式、数据格式 |
| `docs/project_one_pager.md` | 1 页项目说明（可打印 PDF） |
| `docs/boss_message.md` | BOSS 直聘沟通话术 |
| `docs/research_memo.md` | 2 页研究 memo（基于 15 条 pilot） |
| `docs/demo_script.md` | 6 分钟面试演示脚本 |
| `docs/interview_qa.md` | 30 个面试问答 |
| `docs/prd.md` | 1 页 PRD |
| `docs/3-day-plan.md` | 3 天冲刺计划 |

---

## 脚本

| 文件 | 作用 |
| --- | --- |
| `scripts/parse_raw_reviews.py` | 把粘贴的评论文本解析成 CSV |
| `scripts/run_my_data.py` | 对 `data/my_reviews.csv` 跑完整分析 |
| `scripts/check_data.py` | 检查 CSV 格式、产品数、评分分布、重复 |
| `scripts/check_key.py` | 最小 API 请求，验证 Key |
| `scripts/build_demo_results.py` | 重新生成演示模式结果 |
| `scripts/build_docs_html.py` | 把 Markdown 文档转成 HTML |
| `scripts/smoke_test.py` | 离线冒烟测试（mock LLM） |
| `scripts/live_test.py` | 小规模真实 API 测试 |

---

## 安全说明

- `.env` 不在压缩包/仓库里，里面是 API Key
- 不要把自己的 Key 发给面试官或上传公开仓库
- 评论数据仅用于个人研究/面试演示，不要公开传播原始评论
- 如果上传 GitHub，`.gitignore` 已排除 `.venv/`、`.env`、`__pycache__/`
