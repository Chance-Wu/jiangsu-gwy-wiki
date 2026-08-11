# FAQ 与排错

## 1. 没有 API key 能用吗？

能。LLM 不是必需品：分类（规则→关键词→已有知识→LLM）、查重、提取均有离线实现。配置 LLM 后自动升级，见 [配置与 AI 集成](配置与AI集成.md)。

## 2. 添加知识提示"重复"怎么办？

查重（第 29 节）把新知识与库中已有知识做标题/内容相似度比对：

- 确实是同一个知识点 → 不创建，用已有的（或 `gwyiki knowledge merge A B` 合并）
- 确认是新知识点 → `gwyiki knowledge add ... --force`

提示信息会给出重复的目标，例如：

```text
重复：与「增长率」重复（标题相似度 1.00）
```

## 3. 搜索不到刚添加的知识？

`knowledge add` 会自动重建索引。若手工编辑了 Markdown 文件，需要：

```bash
uv run gwyiki rebuild
```

## 4. 数据库删了 / 损坏了？

```bash
rm data/knowledge.db
uv run gwyiki rebuild
```

Markdown 是 Source of Truth（第 56 节），索引与图谱会完整重建；**掌握度**存在 frontmatter 中不受影响；**复习历史**（review_record）是临时统计会清空。

## 5. 知识被分错类了？

```bash
gwyiki knowledge update 标题 --category 行测 数量关系
```

会自动迁移文件位置。分类树用 `gwyiki taxonomy list` 查看。

## 6. 怎么把一段笔记/对话变成知识？

```bash
# 方式一：直接把笔记作为正文
gwyiki knowledge add "标题" --content-file 笔记.md

# 方式二：走 AI 管道（需 Hook 采集或手动事件）
gwyiki event add "对话内容..."
gwyiki inbox process
```

方式二的产物状态为 `candidate`，审核后转正：

```bash
gwyiki knowledge update <ref> --status verified --verified
```

## 7. Hook 没有生成 Inbox 事件？

1. 手动测试：`echo '{"hook_event_name":"Stop","prompt":"测试"}' | uv run python .codex/hooks/stop.py`
2. 查看 `logs/hook.log` 是否有 `hook fired` 记录——有则 Hook 已被触发（问题在解析/写入），没有则 Hook 根本没被拉起
3. 确认 `.zcode/config.json` 的 `hooks.enabled` 为 `true`，且修改后**重启过 ZCode / 重新打开过工作区**
4. 确认在项目目录内会话（ZCode 的 workspace 指向本项目根目录）
5. Hook 命令使用 `${ZCODE_PROJECT_DIR}` 绝对路径 + 项目 `.venv/bin/python`，无需 `uv`、与当前目录无关

## 8. 掌握度一直不变？

掌握度只在两类操作后更新：

```bash
gwyiki review record <ref> --result correct|wrong   # 复习
gwyiki mistake add -k <ref> ...                     # 错题
```

`review today` 只生成列表，**不会**自动更新掌握度（第 21 节）。

## 9. validate 报"无效链接"？

frontmatter 的 `related:` / `relations:` 指向了不存在的知识。处理：

- 先创建目标知识，或
- 编辑文件删掉该行，然后 `gwyiki rebuild`

"孤立知识"是提示（info）级别：该知识没有任何关系，建议补充 `relation add`。

## 10. 重启电脑后 Web UI 没了？

```bash
uv run gwyiki web --port 8000
```

数据都在磁盘上，重新启动即可。

## 11. 为什么有些知识状态是 candidate？

AI 管道（inbox process / Hook 提取）产出的知识默认 `candidate`（第 15/16 节），需人工审核转正。法律/政策/时政类知识请务必核实后再标 `verified`。

## 12. 想让 AI 对话自动沉淀知识，最简路径？

```text
Codex 对话结束 → Hook 写入 Inbox → gwyiki inbox process
→ 新知识（candidate）→ gwyiki knowledge update <ref> --status verified
```

整个链路见 PROJECT_PLAN.md 第 72 节。

## 13. 报错 / 行为异常时怎么排查？

```bash
tail -f logs/app.log        # 主程序日志
tail -f logs/hook.log       # Hook 日志
tail -f logs/extractor.log  # 提取管道日志
tail -f logs/error.log      # 错误汇总
```

或直接联系我们提交 issue（附上相关日志）。
