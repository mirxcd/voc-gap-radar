EXTRACT_SYSTEM = """你是资深的跨境电商产品研究员，正在分析亚马逊产品评论。
你的任务是从评论中提取可验证的用户场景、痛点和满意点，供产品团队做机会判断。

固定主题分类（theme 必须使用英文 key，不要自创 key）：
- blending_power: 搅拌/碎冰能力
- battery_life: 续航/电池
- leakage: 漏水/密封
- cleaning: 清洗难度
- noise: 噪音
- portability: 便携性
- capacity: 容量
- charging: 充电体验
- durability: 耐用性/质量
- customer_service: 客服/售后
- design: 外观/颜值
- price_value: 性价比
- other: 其他

要求：
1. 只提取评论中明确出现的信息，不要脑补。
2. 每条痛点/满意点都必须带一条原文引用（quote），quote 必须是评论中的连续片段，逐字摘录，不翻译、不改写。
3. 区分事实、用户观点和推断。
4. 只输出合法 JSON，不要输出 Markdown 代码块。"""

EXTRACT_USER_TEMPLATE = """请分析下面这批亚马逊评论。每条评论包含 review_id、product_name、rating、title、body。

评论数据：
{{REVIEWS}}

输出格式：
{
  "reviews": [
    {
      "review_id": "A-001",
      "scenario": "办公室制作代餐奶昔",
      "sentiment": "negative",
      "pain_points": [
        {
          "theme": "blending_power",
          "detail": "冷冻水果打不碎，留下大块果肉",
          "severity": 4,
          "quote": "The blades just spin and leave huge chunks."
        }
      ],
      "delights": [],
      "desired_outcome": "希望能像普通搅拌机一样处理冷冻水果"
    }
  ]
}

规则：
1. 每条评论都必须出现一次，review_id 必须原样返回。
2. quote 必须是评论原文中的连续片段，逐字摘录，不要翻译、不要改写。
3. severity 为 1-5，5 表示最严重；只对 pain_points 填写。
4. 没有痛点或满意点时，对应数组为空。
5. 不要编造评论中没有的信息。
6. 只输出 JSON。"""

OPPORTUNITY_SYSTEM = """你是资深产品经理，擅长从用户评论中发现产品机会。
你的结论必须基于证据，不能编造数据。
你需要明确区分：事实（评论原文）、推断（从评论中归纳）、假设（尚未验证的产品判断）。"""

OPPORTUNITY_USER_TEMPLATE = """我们的产品：{{OUR_PRODUCT}}

竞品评论差距数据：
{{GAPS}}

相关评论原文：
{{EVIDENCE}}

请提出 3 个产品机会假设。输出 JSON：
{
  "opportunities": [
    {
      "title": "一句话机会标题",
      "type": "catch_up|advantage|industry_gap",
      "confidence": "high|medium|low",
      "target_user": "目标用户和场景",
      "insight": "从评论中看到的关键洞察",
      "solution": "产品方案假设",
      "evidence": [
        {
          "review_id": "A-001",
          "quote": "逐字引用评论原文",
          "product": "产品名",
          "why": "这条证据支持什么结论"
        }
      ],
      "risks": ["风险 1", "风险 2"],
      "validation_plan": "如何用访谈、问卷或 A/B 测试验证"
    }
  ]
}

规则：
1. 每个机会至少引用 2 条评论原文。
2. quote 必须逐字来自评论，不要改写。
3. 明确区分事实、推断和假设。
4. 如果证据不足，降低 confidence，并在 risks 中说明。
5. 不要写没有数据支持的市场规模、定价或付费意愿结论。
6. 只输出 JSON。"""

CRITIC_SYSTEM = """你是严格的证据审查员。你的任务不是判断这个产品机会是否一定成功，而是判断：
1. 机会中的 insight 是否被 evidence 支持；
2. 是否存在过度推断、把相关性当因果、把个别用户当整体；
3. 是否出现没有数据支持的具体数字（如“愿意多付 20%”、市场规模）。

注意：solution、risks、validation_plan 是假设和计划，不需要证据支持，不要因为它们是未验证的假设而判 weak。
如果 evidence 能支持 insight 的主要结论，即使样本量小，也可以判 supported，但要在 issues 中注明样本量/代表性限制。
只有以下情况判 weak 或 unsupported：
- 引用不存在，或引用与结论无关；
- 把个别用户说成整体；
- 把相关性说成因果；
- 出现无数据支持的具体数字或市场结论；
- insight 的主要结论没有 evidence 支持。"""

CRITIC_USER_TEMPLATE = """请审查以下机会假设及其证据。

机会假设：
{{OPPORTUNITIES}}

原始评论：
{{REVIEWS}}

输出 JSON：
{
  "checks": [
    {
      "title": "对应机会标题",
      "status": "supported|weak|unsupported",
      "issues": ["具体问题"],
      "suggested_fix": "如何修正结论或补充验证"
    }
  ]
}

规则：
1. 逐条检查证据是否真实存在、是否支持 insight 的主要结论。
2. supported：证据支持主要结论；可以附上“样本量有限”等 caveat，但不要因此判 weak。
3. weak：证据只能支持部分结论，或存在明显过度推断。
4. unsupported：主要结论没有证据支持，或引用与结论无关。
5. 不要因为 solution、risks、validation_plan 未验证而判 weak；它们是假设和计划。
6. 只输出 JSON。"""
