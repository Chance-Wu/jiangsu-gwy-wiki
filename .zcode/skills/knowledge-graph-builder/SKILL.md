---
name: knowledge-graph-builder
description: 发现知识之间的关系（related/prerequisite/similar/contrast 等），维护知识图谱。分析知识点关联时使用。
---

# Knowledge Graph Builder（第 45 节）

发现知识之间的关系并维护知识图谱。

## 关系类型（第 17 节）

```text
related        相关
prerequisite   前置知识
successor      后继知识
similar        相似
contrast       对比
belongs_to     归属
tested_by      被题目考查
derived_from   由...推导
caused_by      由...导致
```

## 流程

1. 分析知识点内容与已有知识
2. 找出关系（正文提及、同类主题、先后依赖）
3. 写入 frontmatter `related:`（简单相关）或 `relations:`（类型化关系）：

```yaml
relations:
  - target: 基期量
    type: prerequisite
    confidence: 0.9
```

4. `gwyiki graph build` 重建图谱，检查孤立知识（`gwyiki graph stats`）

## 规则

- 关系目标必须已存在（否则校验报无效链接）
- 不确定的关系 `confidence < 0.8`，等待人工确认
- 不臆造关系：没有依据时宁缺毋滥
