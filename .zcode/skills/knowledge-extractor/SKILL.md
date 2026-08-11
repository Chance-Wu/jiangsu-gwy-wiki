---
name: knowledge-extractor
description: 从对话/笔记/资料中提取江苏省考知识点，生成 KnowledgeCandidate。当需要把一段学习内容转成知识库条目时使用。
---

# Knowledge Extractor（第 43 节）

从对话、笔记、资料中提取考公知识点，输出 `KnowledgeCandidate`。

## 职责

- 从对话中提取知识点（定义、公式、方法、易错点、例题、关联关系）
- 一个知识点对应一个原子主题（第 3.4 节）
- 忽略寒暄与无关内容
- 产出候选（第 16 节），**不直接创建正式知识**

## 流程

1. 阅读输入内容（对话/笔记/资料）
2. 提取候选知识点，每个候选包含：
   - title（简洁原子）
   - category（从 `taxonomy/` 分类树选择，找不到留空）
   - type（concept/formula/method/rule/law/policy/trick/...）
   - summary / core_points / formulas / common_mistakes
   - related_knowledge / prerequisites
3. 交给知识库验证入库

## 输出示例

```json
{
  "title": "增长率",
  "category": ["行测", "资料分析", "增长"],
  "type": "concept",
  "summary": "增长率表示本期与上期相比的增长幅度……",
  "core_points": ["增长率 = 增长量 / 基期量"],
  "formulas": ["增长率 = (现期量 - 基期量) / 基期量"],
  "common_mistakes": ["把增长率与增长量混淆"],
  "related_knowledge": ["增长量", "基期量", "现期量"],
  "prerequisites": ["基期量", "现期量"],
  "confidence": 0.9
}
```

## 规则

- 法律/政策/时政/江苏地方知识 → `verified: false`，等待人工审核（AGENTS.md 第 6/8 节）
- 分类不确定时留空，不要臆造分类
- 与已有知识重复时建议合并，不重复创建（第 29 节）
