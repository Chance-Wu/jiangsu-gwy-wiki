# 江苏省考 AI 知识库（jiangsu-gwy-wiki）

> 基于 **Python + Markdown + SQLite + Knowledge Graph + LLM + Codex CLI + ZCode + Obsidian** 构建的江苏省公务员考试个人 AI 知识管理与学习系统。

详细规划见 [PROJECT_PLAN.md](PROJECT_PLAN.md)。

## 📖 文档

| 文档 | 内容 |
| --- | --- |
| [使用指南](docs/使用指南.md) | 安装、快速开始、日常学习流程 |
| [CLI 命令参考](docs/CLI命令参考.md) | 全部命令与参数 |
| [Web 界面指南](docs/Web界面指南.md) | Dashboard / 知识 / 图谱 / 复习等页面 |
| [配置与 AI 集成](docs/配置与AI集成.md) | LLM / Codex / ZCode Hook / Obsidian / 备份 |
| [FAQ 与排错](docs/FAQ与排错.md) | 常见问题 |

## 核心设计

- **Markdown First**：`knowledge/` 下的 Markdown 是唯一知识资产，数据库/图谱只是可重建的索引
- **Local First**：SQLite + NetworkX 全本地运行，不依赖云端
- **AI Assisted**：AI 负责提取/分类/建议，知识库结构由规则控制，人工可审核
- **稳定分类**：`taxonomy/` 分类树固定，AI 只能建议扩展（第 3.5 节）
- **事件驱动**：Codex / ZCode Hook → Event → Inbox → Worker → Repository（第 3.6 节）

## 快速开始

```bash
# 1. 安装依赖（uv 自动管理 Python 3.12+）
uv sync

# 2. 初始化
uv run gwyiki init

# 3. 创建知识（自动分类到 行测/资料分析/增长）
uv run gwyiki knowledge add "增长率"

# 4. 搜索
uv run gwyiki search "增长率"

# 5. 建立关系
uv run gwyiki relation add 增长率 增长量 related

# 6. 构建图谱
uv run gwyiki graph build

# 7. 处理 Inbox（Hook 采集的对话 → AI 提取 → Markdown）
uv run gwyiki inbox process

# 8. 题库 / 错题 / 掌握度 / 复习（M5）
uv run gwyiki question add "2024年江苏粮食总产量同比增速为？" --category 行测 资料分析 --year 2024 --answer B --knowledge 增长率
uv run gwyiki mistake add --question q2024-001 --knowledge 增长率 --type concept_error --reason "混淆增长率与增长量"
uv run gwyiki review today
uv run gwyiki review record 增长率 --result correct --confidence 0.8
uv run gwyiki review mastery

# 9. 校验 / 重建
uv run gwyiki validate
uv run gwyiki rebuild

# 10. 启动 Web UI（第 35-38 节 / Milestone 6）
uv run gwyiki web --port 8000
# 打开 http://127.0.0.1:8000
```

> `uv run gwyiki` 等价于安装后的 `gwyiki`（`uv sync` 后也可直接 `gwyiki`）。

## Web UI（Milestone 6）

FastAPI + Jinja2 + 原生 JS（零构建依赖、离线可用），启动：

```bash
uv run gwyiki web --port 8000
```

| 页面 | 说明 |
| --- | --- |
| `/` Dashboard | 知识点/题目/错题/关系统计、待审核、今日复习、近期新增、薄弱点 |
| `/knowledge` | 第 37 节：搜索 + 分类/标签/难度/掌握度/状态过滤（实时），详情页含掌握度与复习表单 |
| `/questions` | 题库列表 + 题目详情（折叠答案） |
| `/mistakes` | 错题列表 + 详情 + 一键解决 |
| `/graph` | 力导向知识图谱（SVG，点击节点跳转） |
| `/review` | 今日复习列表（第 40 节公式排序）+ 掌握度总览 |
| `/search` | FTS5 全文搜索 |
| `/inbox` | Inbox 事件 + 一键处理 |
| `/settings` | 配置与统计 |

## 目录结构

```text
app/          核心代码（cli / core / models / collector / extractor / repository / graph / llm / learning / services）
taxonomy/     分类体系（taxonomy.yaml + 行测/申论/公基/江苏特色）
knowledge/    Markdown 知识资产（Source of Truth）
questions/    题库（questions/行测/资料分析/2025/001.md）
mistakes/     错题（mistakes/行测/ms-20260811-001.md）
sources/inbox/  Hook 采集的事件（JSON）
graph/        图谱导出（knowledge.json / knowledge.graphml）
data/         SQLite 索引（可删除，gwyiki rebuild 重建）
templates/    Markdown 模板
scripts/      运维脚本
docs/         使用文档
tests/        测试
.codex/       Codex Hook（对话 → Inbox）
.zcode/       ZCode Hook / Skills / Commands
```

## LLM 配置（可选）

未配置时全流程离线可用（规则/关键词分类与提取）；配置后自动启用 OpenAI 兼容接口：

```bash
cp .env.example .env
# 填写 LLM_ENABLED=true、LLM_API_KEY、LLM_BASE_URL、LLM_MODEL
# DeepSeek / OpenAI / GLM / Qwen 均可
```

## 第一条自动化链路（PROJECT_PLAN.md 第 72 节）

```text
用户在 Codex/ZCode 中提问
  → Hook 采集对话 → sources/inbox/20260811-001.json
  → gwyiki inbox process
  → Knowledge Extractor（LLM 或规则）
  → 分类（行测/资料分析/增长）
  → 查重（重复则建议合并）
  → 写 Markdown → 重建 SQLite 索引 → 更新知识图谱
  → Obsidian 直接可见 [[增长率]] [[增长量]]
```

## 测试

```bash
uv run pytest
```

## License

[MIT](LICENSE)
