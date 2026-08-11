---
name: mistake-analyzer
description: 分析错题：为什么错、错在哪个知识点、属于什么错误类型、如何避免。记录错题时使用。
---

# Mistake Analyzer（第 46 节）

分析错题并录入知识库。

## 分析维度

- **为什么错**：找到根本原因（概念混淆 / 公式用错 / 计算失误 / 题干误读 / 逻辑错误 / 粗心 / 时间不足）
- **错在哪个知识点**：定位到知识库中的知识点（`gwyiki search` 查找，或补建知识点）
- **属于什么错误类型**（第 20 节）：concept_error / formula_error / calculation_error / reading_error / logic_error / careless / time_management / unknown
- **如何避免**：给出可执行的方法

## 流程

1. 阅读错题（题干、你的作答、正确答案、解析）
2. 定位知识点：`gwyiki search "关键词"`；若不存在则 `gwyiki knowledge add`
3. 录入错题：

```bash
gwyiki mistake add --question q2025-001 --knowledge 增长率 \
  --type concept_error --reason "把增长量与增长率混淆" \
  --correction "增长量是绝对量，增长率是相对量；看到%用增长率"
```

4. 系统自动反馈到知识点掌握度（错误次数 +1，拉低掌握度）

## 规则

- 错误类型不确定时用 `unknown`，不要猜测
- 每次考试/练习后批量录入，分析要具体到知识点层级
