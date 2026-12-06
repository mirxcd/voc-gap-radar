# VOC Gap Radar

把竞品评论变成“我们该做什么产品”的证据链。

这是一个面试作品原型，面向跨境电商 SaaS / Amazon 卖家场景。它不是万能聊天机器人，而是一个有证据约束的 agentic workflow：

```text
评论 CSV → 结构化提取 → 主题聚合 → 跨产品差距 → 机会假设 → 证据审查 → 报告
```

- **输入**：1 个自家产品 + 2-3 个竞品的评论 CSV
- **输出**：痛点地图、差距矩阵、Top 3 产品机会、原文证据、风险、验证计划
- **特色**：每条机会都带原文引用；Critic 会主动标出过度推断和无证据结论
- **技术**：Python + Streamlit + pandas + OpenAI-compatible LLM API

快速开始：双击 run.bat，浏览器打开 http://localhost:8501；没有 API Key 也能用演示模式。
---

## 3 分钟跑起来

### 1. 双击 `run.bat`

第一次会自动创建虚拟环境并安装依赖，然后在浏览器打开：

```text
http://localhost:8501
```

如果浏览器没有自动打开，手动访问上面的地址。

### 2. 先用演示模式看效果

左侧默认是 **演示模式**，不需要 API Key。点击 **查看示例分析** 或 **开始分析**，就能看到完整流程：

- 120 条合成评论（3 个产品）
- 痛点地图
- 差距矩阵
- 3 个机会假设
- 证据审查（其中一个机会会被标为“证据不足”）

演示数据是合成的，只用于展示方法。面试时建议换成真实评论。

### 2.1 查看已采集的真实数据 pilot

项目里已经有一版 15 条真实评论（3 个产品 × 5 条）：

```text
data/my_reviews.csv      # 真实评论
data/my_results.json     # 已跑完的分析结果
data/my_report.md        # 可读的 Markdown 报告
```

在左侧点击 **「加载上次分析结果」**，不需要 API Key，也不会重新花钱。

> 这版样本很小（Amazon 账号中途被限制查看评论），结论只能算假设。面试时请主动说明这一点。

### 3. 想分析自己的数据？配置 API Key

在项目根目录复制 `.env.example` 为 `.env`：

```powershell
Copy-Item .env.example .env
```

然后编辑 `.env`，填入你的 Key。推荐 DeepSeek（国内可用、便宜）：

```env
LLM_API_KEY=sk-你的key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

如果使用 OpenAI：

```env
LLM_API_KEY=sk-你的key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

保存后回到页面，左侧切换到 **实时分析**，上传 CSV，选择“我们的产品”，点击 **开始分析**。

> 没有 API Key 时，实时分析会提示配置；演示模式仍然可用。

---

## CSV 格式

最少需要这些列（列名支持中英文别名）：

```csv
review_id,product_name,rating,title,body
A-001,FreshGo 便携榨汁机,2,Couldn't handle frozen fruit,"Tried to blend frozen berries and it left big chunks."
B-001,BlendGo 2 便携榨汁机,5,Surprisingly powerful,"Crushed ice cubes without any problem."
```

可选列：

| 列 | 说明 |
| --- | --- |
| `asin` | Amazon ASIN |
| `date` | 评论日期 |
| `variant` | 颜色/规格 |
| `product_id` | 产品短 ID；不填则用产品名 |

建议：

- 2-4 个产品
- 每个产品 30-50 条评论（最少 20 条）
- 至少包含 1 个自家产品和 1 个竞品
- 评论语言可以是英文或中文

### 不会从零建表？用收集模板

打开：

```text
data/collection_worksheet.csv
```

里面已经预填好 3 个产品 × 40 条评论的 `review_id` 和 `product_name`，你只需要：

1. 把 `[我们的产品]`、`[竞品1]`、`[竞品2]` 改成真实产品名
2. 粘贴 `rating`、`title`、`body`
3. 另存为 `data/my_reviews.csv`

### 上传前检查数据

双击：

```text
check_data.bat
```

它会检查：

- 产品数是否足够
- 每个产品评论数
- 评分分布
- 重复评论
- 差评/好评比例

根据提示补齐数据，再上传到 app。

---

## 项目结构

```text
voc-gap-radar/
├─ app.py                    # Streamlit UI
├─ core.py                   # 数据清洗、主题聚合、差距计算、报告
├─ pipeline.py               # LLM 提取、机会生成、Critic 审查
├─ config.py                 # .env 读取
├─ prompts.py                # 所有提示词
├─ evaluate.py               # baseline vs Agent 的评估脚本
├─ run.bat                   # 一键启动
├─ requirements.txt
├─ .env.example
├─ data/
│  ├─ generate_sample_data.py  # 合成数据生成器
│  ├─ sample_reviews.csv       # 120 条演示评论
│  ├─ gold_set.csv             # 57 条人工标注（演示用）
│  ├─ reviews_template.csv     # 真实数据填写模板
│  └─ demo_results.json        # 演示模式预计算结果
├─ scripts/
│  ├─ build_demo_results.py    # 重新生成 demo_results.json
│  └─ smoke_test.py            # 离线冒烟测试（不需要 API Key）
└─ docs/
   ├─ demo_script.md           # 6 分钟面试演示脚本
   ├─ research_memo.md         # 2 页研究 memo 模板
   ├─ prd.md                   # 1 页 PRD 模板
   └─ 3-day-plan.md            # 3 天冲刺计划
```

---

## 评估

### 引用准确率

程序会逐条检查机会中的 quote 是否出现在对应评论原文中。改写或编造的引用会被标为“原文未找到”。

### Gold set 召回率

`data/gold_set.csv` 包含 57 条人工标注的评论主题。实时模式会自动计算：

```text
Gold set 召回率 = Agent 正确识别的主题数 / 标注总数
```

### Baseline 对比

配置 API Key 后运行：

```powershell
.venv\Scripts\python.exe evaluate.py
```

脚本会对比：

1. **one-shot baseline**：一个简单 prompt 直接提取痛点主题
2. **完整 Agent**：结构化提取 + 证据 + Critic

结果保存到 `data/evaluation.json`。

> 注意：内置 gold set 是基于合成数据的，只用于演示评估流程。换成真实数据后，需要重新人工标注，再引用指标。

---

## 面试怎么用

1. 先读 `docs/demo_script.md`，按 6 分钟脚本练 3 遍。
2. 打开 `docs/research_memo.md`，把里面的数据来源、样本量、发现换成你的真实情况。
3. 打开 `docs/prd.md`，准备回答“如果接入我们产品，怎么做”。
4. 面试前 10 分钟跑一次 `run.bat`，确认演示模式能打开；再准备一个 2 分钟录屏，防止现场网络/API 出问题。

---

## 常见问题

**Q：没有 API Key 能演示吗？**  
可以。演示模式使用预计算结果，完整 UI 和报告都能看。

**Q：演示数据是真实的吗？**  
不是。`data/sample_reviews.csv` 是合成数据，用来展示方法。面试时要明确说明，最好替换成真实评论。

**Q：为什么不用一个 prompt 直接总结？**  
因为摘要不等于决策。这个原型要解决的是跨产品对齐、证据约束和可验证的机会假设，需要多步流程和 Critic。

**Q：这是 Agent 还是 workflow？**  
它是一个 agentic workflow：有工具调用、结构化中间产物、自我校验和人工复核。没有做成完全自主，是为了可解释和可验证。

**Q：数据会上传到哪？**  
只会在你配置的 LLM API 请求中发送评论文本。不要上传包含个人信息或商业机密的敏感数据；演示请用公开数据或脱敏数据。

---

## 声明

这是一个独立的研究/面试作品原型，不代表任何公司官方产品。演示数据为合成数据，结论仅用于展示方法，不构成真实业务建议。
