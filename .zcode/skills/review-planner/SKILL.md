---
name: review-planner
description: 根据掌握度、错题、重要度、复习时间生成今日学习计划。需要制定复习计划时使用。
---

# Review Planner（第 47 节）

根据掌握度 / 错题 / 重要度 / 复习时间，生成今日学习计划。

## 数据来源

- 今日复习列表：`gwyiki review today`
- 掌握度总览：`gwyiki review mastery`
- 薄弱知识点：按掌握度升序排序的前 N 个

## 流程

1. 获取今日复习列表：`gwyiki review today --limit 10`
2. 结合薄弱点（`gwyiki review mastery` 中 score 最低的项）与未解决错题（`gwyiki mistake list --unresolved`）
3. 制定计划：

```text
今日学习计划（YYYY-MM-DD）
1. 复习到期知识点（review today 前 5 项，逐项 gwyiki review record --result ...）
2. 重做未解决错题（与对应知识点联动）
3. 新增学习：薄弱分类下的新知识
```

4. 复习完成后记录结果：`gwyiki review record <ref> --result correct|wrong --confidence 0.8`
5. 更新计划执行情况

## 规则

- 优先复习：已到期 > 薄弱但未到期 > 新知识
- 每次复习后都要 `gwyiki review record`，掌握度才会动态更新（第 21 节）
- 高重要度（importance 4-5）的知识优先安排
