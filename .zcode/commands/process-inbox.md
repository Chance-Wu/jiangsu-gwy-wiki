---
name: process-inbox
description: 处理 Inbox 中待处理的知识事件（提取→分类→查重→入库）
---

# 处理 Inbox

处理 `sources/inbox/` 中 pending 状态的事件：AI 提取 → 自动分类 → 查重 → 写入 Markdown → 重建索引与图谱。

## 步骤

1. 查看待处理事件：

```bash
gwyiki inbox list --status pending
```

2. 执行处理：

```bash
gwyiki inbox process
```

3. 检查结果：

```bash
gwyiki validate
gwyiki graph build
gwyiki stats
```

4. 重复的知识执行合并（不要删除）：

```bash
gwyiki knowledge merge <保留> <重复>
```

## 注意

- 未配置 LLM 时使用规则提取（离线可用）
- 失败的事件会标记为 failed，可查看 logs/extractor.log 定位原因
