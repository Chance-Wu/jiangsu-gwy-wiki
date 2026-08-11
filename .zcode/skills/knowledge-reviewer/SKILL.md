---
name: knowledge-reviewer
description: 检查知识是否正确、重复、分类合理、结构完整、存在事实风险。审核知识库条目时使用。
---

# Knowledge Reviewer（第 44 节）

检查知识是否：

- **正确**：内容无事实错误（尤其法律/政策/时政/江苏地方知识）
- **重复**：与已有知识同义（可用 `gwyiki search` 或标题相似度判断）
- **分类合理**：分类路径合法且语义匹配
- **结构完整**：frontmatter 字段齐全、正文结构完整（第 13 节）
- **存在事实风险**：高风险内容必须 `verified: false`

## 审核流程

1. 读取知识文件（frontmatter + 正文）
2. 运行 `gwyiki validate` 检查自动问题
3. 对高风险内容（法律/政策/时政/江苏）核实来源
4. 重复知识 → 建议 `gwyiki knowledge merge A B`，不自动删除
5. 审核通过 → `gwyiki knowledge update <ref> --status verified --verified`

## 输出

按以下格式给出结论：

```text
[通过/修改/拒绝] <知识标题>
- 问题 1：...
- 建议：...
```
