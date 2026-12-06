# VOC Gap Radar

把竞品评论变成“我们该做什么产品”的证据链。

一个面向跨境电商 / Amazon 卖家场景的 LLM Agent 原型。它不是评论摘要工具，而是把非结构化评论转化成**可验证的产品机会假设**。

```text
评论 CSV
  → 结构化提取（场景 / 痛点 / 满意点 + 原文引用）
  → 主题聚合
  → 跨产品差距计算
  → 机会假设生成
  → Critic 证据审查
  → Markdown 报告
```

---

## 它做什么

- **输入**：1 个自家产品 + 2-3 个竞品的评论 CSV
- **输出**：痛点地图、差距矩阵、Top 3 产品机会、原文证据、风险、验证计划
- **特色**：每条机会都带原文引用；Critic 会主动标出过度推断和无证据结论
- **技术**：Python + Streamlit + pandas + OpenAI-compatible LLM API

---

## 当前状态

- 15 条真实评论 pilot（3 个产品 × 5 条）
- 3 个机会假设：搅拌性能、易清洗、耐用性
- 9/9 条引用可回溯
- **样本量有限，结论应视为待验证的假设，不是最终结论**

---

## 快速开始

```powershell
cd "$HOME\Desktop\voc-gap-radar"
.\run.bat
```

浏览器打开：

```text
http://localhost:8501
```

首次运行会自动创建虚拟环境并安装依赖。

---

## 两种模式

### 演示模式

左侧默认是「演示模式」，不需要 API Key。点击「查看示例分析」可以查看 120 条合成评论的完整流程。

### 实时分析

在项目根目录创建 `.env`：

```env
LLM_API_KEY=sk-your-key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

然后左侧切换到「实时分析」，上传 CSV。

> 没有 API Key 也可以使用演示模式，或点击「加载上次分析结果」查看已有的 15 条真实评论 pilot。

---

## 数据格式

最少需要：

```csv
review_id,product_name,rating,title,body
A-001,FreshGo 便携榨汁机,2,Couldn't handle frozen fruit,"Tried to blend frozen berries and it left big chunks."
B-001,BlendGo 2 便携榨汁机,5,Surprisingly powerful,"Crushed ice cubes without any problem."
```

可选列：`asin`、`date`、`variant`、`product_id`。

建议：

- 2-4 个产品
- 每个产品 30-50 条评论（最少 20 条）
- 至少包含 1 个自家产品和 1 个竞品

---

## 项目结构

```text
voc-gap-radar/
├─ app.py                    # Streamlit UI
├─ core.py                   # 数据清洗、主题聚合、差距计算、报告
├─ pipeline.py               # LLM 提取、机会生成、Critic 审查
├─ prompts.py                # 所有提示词
├─ config.py                 # .env 读取
├─ evaluate.py               # baseline vs Agent 评估
├─ run.bat                   # 一键启动
├─ data/
│  ├─ sample_reviews.csv     # 120 条合成演示评论
│  ├─ my_reviews.csv         # 15 条真实评论 pilot
│  ├─ my_results.json        # pilot 分析结果
│  └─ my_report.md           # pilot 报告
├─ docs/
│  ├─ project_one_pager.md   # 1 页项目说明
│  ├─ research_memo.md       # 研究 memo
│  ├─ demo_script.md         # 演示脚本
│  ├─ interview_qa.md        # 问答准备
│  └─ prd.md                 # PRD
└─ scripts/
   ├─ parse_raw_reviews.py   # 评论文本 → CSV
   ├─ check_data.py          # 数据检查
   └─ run_my_data.py         # 跑真实数据分析
```

---

## 评估

- **引用准确率**：程序逐条检查 quote 是否出现在原文中
- **Critic**：检查过度推断、样本偏差、无依据的定价结论
- **Gold set**：内置 57 条合成数据标注，实时模式下计算主题召回率
- **Baseline**：`evaluate.py` 对比 one-shot prompt 和完整 Agent

> 当前 pilot 的评估重点是“错误能不能被暴露出来”，而不是追求一个虚高的准确率。

---

## 局限

- 15 条样本很小，1 条评论就会让痛点率变化 20 个百分点
- 评论复制时使用了浏览器翻译，存在翻译偏差
- 缺少 2-3★ 中评、ASIN、购买验证等元数据
- 单时间点，无法看趋势
- LLM 可能把相关性说成因果，所有机会都需要访谈或 A/B 测试验证

---

## 文档

- [1 页项目说明](docs/project_one_pager.md)
- [研究 Memo](docs/research_memo.md)
- [演示脚本](docs/demo_script.md)
- [PRD](docs/prd.md)

---

## 声明

这是一个独立的产品研究原型，不代表任何公司官方产品。演示数据为合成数据，结论仅用于展示方法，不构成真实业务建议。
