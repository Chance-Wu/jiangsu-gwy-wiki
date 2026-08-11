---
name: extract-knowledge
description: 把当前对话中的考公知识提取为候选知识点并入库
---

# 提取当前对话知识

把本次对话/内容中的江苏省考知识点提取为候选并写入知识库。

## 步骤

1. 阅读当前对话内容
2. 按 knowledge-extractor 规范提取候选知识点（原子主题、分类合法、高风险内容标注未核实）
3. 逐一执行入库：

```bash
gwyiki knowledge add "知识标题" --summary "摘要" --type concept --tag 标签
```

若与已有知识重复，改为建议合并：

```bash
gwyiki knowledge merge <目标> <重复知识>
```

4. 最后执行：

```bash
gwyiki validate
gwyiki graph build
```

## 注意

- 不要自动分类到不存在的分类；不确定时用 `--no-classify`
- 法律/政策/时政内容保持 `verified: false`，等待人工审核
