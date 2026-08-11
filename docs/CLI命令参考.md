# CLI 命令参考

> 所有命令通过 `uv run gwyiki <命令>` 或 `gwyiki <命令>` 执行。可用 `gwyiki --help` 或 `gwyiki <子命令> --help` 查看参数。

## 全局

| 命令 | 说明 |
| --- | --- |
| `gwyiki --version` | 显示版本 |
| `gwyiki init` | 初始化项目（目录/配置/分类/数据库/图谱） |
| `gwyiki web --port 8000` | 启动 Web UI |
| `gwyiki stats` | 知识库统计（知识/题目/错题/关系/掌握度/校验） |

## 知识点

### 添加

```bash
gwyiki knowledge add "标题" [选项]
```

| 选项 | 说明 |
| --- | --- |
| `-c, --category 行测 资料分析` | 分类路径（可重复传参：`-c 行测 -c 资料分析`） |
| `-s, --summary` | 摘要 |
| `--content` / `--content-file` | 正文 / 从文件读正文 |
| `--type` | concept / formula / method / rule / law / policy / trick / mistake / summary 等 |
| `--difficulty 1-5` | 难度（默认 2） |
| `--importance 1-5` | 重要度（默认 3） |
| `--tag` | 标签（可重复） |
| `--status` | captured / candidate / reviewing / published / verified / deprecated |
| `--force` | 与已有知识重复时强制创建 |
| `--no-classify` | 跳过自动分类 |

**自动行为**：查重 → 自动分类 → 生成 frontmatter（拼音 slug）→ 落盘 `knowledge/<科目>/<路径>/<标题>.md` → 重建索引与图谱。

### 查看 / 列表

```bash
gwyiki knowledge show <slug或标题> [--content]   # 详情（--content 显示正文）
gwyiki knowledge list [--status published] [--category 行测/资料分析] [--limit 100]
gwyiki knowledge status                            # 按状态统计
```

### 更新 / 合并 / 删除

```bash
gwyiki knowledge update <ref> --title 新标题 --status verified --verified \
  --summary 新摘要 --category 行测 数量关系 --importance 5 --tag 标签 \
  --content-file 正文.md                       # 标题/分类变化自动迁移文件
gwyiki knowledge merge <保留> <被合并>           # A B → A，B 标记 deprecated
gwyiki knowledge delete <ref> --yes              # 危险操作，需确认
```

## 搜索

```bash
gwyiki search "增长率" [--limit 20]
```

SQLite FTS5 全文搜索（标题/摘要/正文），不可用时自动回退 LIKE。

## 关系

```bash
gwyiki relation add <源> <目标> <类型>   # 类型: related/prerequisite/successor/similar/contrast/belongs_to/tested_by/derived_from/caused_by
gwyiki relation list
```

关系持久化在源知识 frontmatter 的 `relations:` 块中（Markdown 为准）。

## 知识图谱

```bash
gwyiki graph build              # 导出 graph/knowledge.json + graph/knowledge.graphml
gwyiki graph show <ref> [--depth 2]   # 局部图谱（含 cat:分类路径）
gwyiki graph stats              # 节点/边/孤立知识统计
```

## 题库

```bash
gwyiki question add "题干" --year 2024 -c 行测 -c 资料分析 \
  --type single --difficulty 3 --answer "B" --analysis "解析" -k 增长率 -k 基期量
gwyiki question list [--subject 行测] [--year 2024] [--limit 50]
gwyiki question show q2024-001 [--analysis]
```

- 落盘 `questions/<科目>/<模块>/<年份>/NNN.md`，id 自动编号（q2024-001）
- `-k/--knowledge` 关联知识点 → 图谱自动建立 `tested_by` 边

## 错题

```bash
gwyiki mistake add --question q2024-001 -k 增长率 \
  --type concept_error --reason "为什么错" --correction "如何避免"
gwyiki mistake list [--unresolved | --resolved] [--limit 50]
gwyiki mistake show <id>
gwyiki mistake resolve <id> [--no-resolve]   # 标记已解决/未解决
```

- 落盘 `mistakes/<科目>/<id>.md`；关联知识点时自动反馈掌握度（错误次数 +1）

## 复习与掌握度

```bash
gwyiki review today [--limit 10] [--all]      # 今日复习列表（评分排序）
gwyiki review record <ref> --result correct|wrong --confidence 0.8 --duration 30
gwyiki review mastery [ref]                   # 掌握度总览（score/置信度/复习/正确/错误/上次复习）
gwyiki review history [ref] [--limit 20]      # 复习历史（review_record 表）
```

**复习评分**（第 40 节）= 重要度 × 薄弱(1−掌握度) × 逾期因子 × 错题因子；复习间隔 1/2/4/8/16/30/60 天递增。

## Inbox 与导入

```bash
gwyiki inbox list [--status pending]     # 查看 Hook 采集的事件
gwyiki inbox process [--event <id>]      # 处理：提取→分类→查重→写 Markdown→重建
gwyiki import <目录>                     # .md 入库；其他资料归档到 sources/materials/
gwyiki event add "内容"                  # 手动写入事件（调试用，隐藏命令）
```

## 分类体系

```bash
gwyiki taxonomy list                     # 四个科目 + 节点数
gwyiki taxonomy show 行测                 # 展开某科目分类树
```

## 校验与重建

```bash
gwyiki validate [--strict]   # 质量检查；--strict 存在错误时退出码非 0
gwyiki rebuild               # 从 Markdown + Inbox 重建 SQLite 索引与图谱
```

## 运维脚本（scripts/）

| 脚本 | 等价命令 |
| --- | --- |
| `python scripts/init_db.py` | 初始化数据库 |
| `python scripts/rebuild_index.py` | `gwyiki rebuild` |
| `python scripts/rebuild_graph.py` | `gwyiki graph build` |
| `python scripts/validate.py` | `gwyiki validate` |
| `python scripts/migrate.py` | 迁移脚手架（当前直接重建） |
