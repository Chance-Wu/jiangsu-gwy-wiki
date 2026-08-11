# AGENTS.md —— 江苏省考 AI 知识库协作规范

> Codex 与 ZCode 均须遵守本文件。项目规划见 [PROJECT_PLAN.md](PROJECT_PLAN.md)。

## 1. 项目目标

构建一个以 **Markdown 为知识资产**、以 **SQLite 为索引**、以 **知识图谱为关系层**、以 **AI 为整理助手** 的江苏省考个人知识库。

核心原则（第 79 节）：

```
知识 > 功能          Markdown > Database      稳定分类 > AI 自由分类
AI 辅助 > AI 接管    自动采集 > 手工整理        关系 > 文件夹
```

## 2. 目录规范

| 目录 | 含义 |
| --- | --- |
| `knowledge/` | **唯一知识资产**（Source of Truth），一个文件一个知识点 |
| `taxonomy/` | 分类体系 YAML，稳定，顶层固定 |
| `questions/` | 题库（Markdown），`questions/<科目>/<模块>/<年份>/NNN.md` |
| `mistakes/` | 错题（Markdown），`mistakes/<科目>/<id>.md` |
| `sources/inbox/` | Hook 采集的事件（JSON），处理后标记状态 |
| `graph/` | 图谱导出（knowledge.json / knowledge.graphml，可重建） |
| `data/` | SQLite 索引（可删除重建，禁止当作核心资产） |
| `templates/` | Markdown 模板 |
| `logs/` | 日志（不提交 Git） |
| `app/` | 核心代码：cli / core / models / collector / extractor / repository / graph / llm / learning / services |

## 3. Markdown 规范

- 每个知识点文件必须有 **frontmatter**：`id`（拼音 slug）、`title`、`category`（分类路径）、`type`、`difficulty`、`importance`、`status`、`tags`、`verified`、`confidence`、`created_at`、`updated_at`
- 正文结构（第 13 节）：`## 1. 定义` `## 2. 核心公式` `## 3. 常见题型` `## 4. 解题技巧` `## 5. 易错点` `## 6. 典型例题` `## 7. 关联知识` `## 8. 复习记录`
- 一个文件原则上对应一个原子知识点（第 3.4 节），禁止「数量关系.md」式大杂烩
- 关联知识使用 Obsidian 双链：`[[增长率]]`

## 4. 知识分类规范

- 一级分类固定：`行测 / 申论 / 公基 / 江苏特色`（第 7 节）
- **禁止 AI 修改顶层分类或删除分类节点**（第 3.5 节）；扩展只能在既有节点下新增，且需人工确认
- 分类必须存在于 taxonomy/*.yaml，否则校验失败

## 5. 知识命名规范

- 标题：简洁、原子、无歧义（如「增长率」而不是「资料分析那些事儿」）
- id/slug：中文标题转拼音，层级拼接（如 `增长率` → `xingce-ziliao-zengzhang-zengzhanglv`）
- 类型（第 14 节）：concept / formula / method / rule / theory / fact / law / policy / example / trick / mistake / summary
- 状态（第 15 节）：captured → candidate → reviewing → published → verified；错误知识 → deprecated

## 6. AI 输出规范

- AI 不直接创建正式知识：先产出 **KnowledgeCandidate**（第 16 节），状态为 `candidate`
- AI 输出必须：分类合法、无事实性断言（法律/政策/时政/江苏地方知识必须标注 `verified: false` 供人工审核）
- 新增分类、删除知识、批量移动知识 = **禁止**（第 63/64 节），只能建议

## 7. 禁止修改规则

AI 默认不得执行：

```text
删除知识 / 删除数据库 / 修改 taxonomy 顶层 / 批量移动知识
```

这些操作必须由人工通过 CLI 确认后执行（`gwyiki knowledge delete --yes` 等）。

## 8. 审核规则

- 法律、政策、时政、江苏地方知识等高风险内容，`verified` 必须为 `false`，等待人工核实
- 发现重复知识：建议合并（`gwyiki knowledge merge A B`），不要自动删除
- 审核通过后：`gwyiki knowledge update <ref> --status verified`

## 9. 题目 / 错题 / 掌握度规范（M5）

- 题目：`gwyiki question add`，frontmatter 关联知识点（`knowledge:` 列表），图谱自动建立 `tested_by` 关系
- 错题：`gwyiki mistake add`，错误类型限第 20 节枚举；错题自动反馈知识点掌握度（错误次数 +1）
- 掌握度（第 21 节）持久化在知识 frontmatter 的 `mastery:` 块中，随复习/错题动态变化；`review_record` 只是历史统计，重建索引后丢失不影响掌握度
- 复习：每天 `gwyiki review today`，完成后必须 `gwyiki review record <ref> --result correct|wrong`，掌握度才会更新

## 10. 测试规则

- 修改 `app/` 代码后必须运行：`uv run pytest`
- 新增功能需配套单元测试（分类器/去重/Markdown/数据库等）
- 验收标准见 PROJECT_PLAN.md 第 76 节（A-I）

## 11. Git 规范

- `main` 分支为稳定知识库
- Commit 前缀（第 58 节）：

```text
knowledge: add growth rate
knowledge: update percentage point
taxonomy: update data-analysis
graph: rebuild relations
```

- 禁止提交：`.env`、`data/*.db`、`logs/*.log`（见 .gitignore）

## 12. 自动化闭环（第 72 节）

```text
Codex/ZCode 对话 → Hook 采集 → sources/inbox/*.json
→ gwyiki inbox process → AI 提取/分类/查重
→ knowledge/*.md（Markdown 资产）→ SQLite 索引 → 知识图谱 → Obsidian 可见
```

Hook 只采集，Worker 只分析，Repository 只保存，职责分离（第 48 节）。
