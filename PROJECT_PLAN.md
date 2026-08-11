# 江苏省考 AI 知识库项目规划文档

> 项目名称：`jiangsu-gwy-wiki`
>
> 项目定位：基于 Python + Markdown + SQLite + Knowledge Graph + LLM + Codex CLI + ZCode + Obsidian 构建的江苏省公务员考试个人 AI 知识管理与学习系统。

------

# 1. 项目概述

## 1.1 项目背景

传统考公资料通常以以下形式存在：

- PDF
- Word
- 网课笔记
- 微信聊天记录
- 浏览器收藏
- Markdown
- 错题本
- Excel
- 各种题库

这些资料存在几个核心问题：

1. 知识分散
2. 分类混乱
3. 知识之间缺少关系
4. 学过的知识难以持续沉淀
5. AI 对话产生的大量知识容易丢失
6. 错题与知识点无法建立长期关联
7. 无法准确知道自己的薄弱知识点
8. 随着资料增加，知识库越来越难维护

因此建立一个：

> **以 Markdown 为核心知识资产、以知识图谱为关系层、以 AI 为知识整理助手、以题目和错题为学习反馈的数据驱动型江苏省考知识库。**

------

# 2. 项目核心目标

项目最终不是一个简单的 Markdown 文件管理器。

最终目标：

> **建立一个能够持续自动吸收知识、整理知识、建立知识关系、分析薄弱点并辅助复习的个人江苏省考 AI Knowledge OS。**

核心闭环：

```text
学习
 ↓
AI 对话
 ↓
知识产生
 ↓
Hook 自动采集
 ↓
知识提取
 ↓
自动分类
 ↓
去重
 ↓
建立关系
 ↓
Markdown 知识库
 ↓
题目关联
 ↓
错题反馈
 ↓
掌握度计算
 ↓
复习推荐
 ↓
继续学习
```

------

# 3. 设计原则

## 3.1 Markdown First

Markdown 是最终知识资产。

数据库、AI、图谱都是辅助设施。

即：

```text
Markdown
    ↓
知识资产
```

而不是：

```text
Database
    ↓
唯一知识来源
```

即使 Python 项目未来停止维护，Markdown 知识仍然可以直接使用。

------

## 3.2 Local First

优先本地运行：

```text
Python
SQLite
Markdown
Git
Obsidian
NetworkX
```

尽量避免第一阶段依赖云端数据库。

------

## 3.3 AI Assisted，不是 AI Controlled

AI 负责：

- 提取
- 分类
- 总结
- 建议关系
- 查重
- 生成草稿
- 分析错题

但最终知识库结构由规则控制。

尤其是：

- 法律
- 政策
- 时政
- 江苏地方知识

必须支持人工审核。

------

## 3.4 Knowledge Atomicity

一个 Markdown 文件原则上对应一个核心知识点。

避免：

```text
数量关系.md
```

这种超级大文件。

应该：

```text
等差数列.md
等差数列通项.md
等差数列求和.md
等差数列中项.md
```

------

## 3.5 Stable Taxonomy

分类树必须稳定。

AI 可以：

```text
建议新增分类
```

但不能：

```text
自动修改顶层分类
```

避免知识库目录不断变化。

------

## 3.6 Event Driven

Codex / ZCode 不直接修改知识库。

统一采用：

```text
Agent
 ↓
Hook
 ↓
Event
 ↓
Inbox
 ↓
Knowledge Worker
 ↓
Knowledge Repository
```

实现 Agent 与知识库解耦。

------

# 4. 系统总体架构

```text
                       ┌─────────────────────┐
                       │        用户          │
                       │  学习 / 刷题 / 对话   │
                       └──────────┬──────────┘
                                  │
                 ┌────────────────┼────────────────┐
                 │                │                │
                 ▼                ▼                ▼
             Codex CLI          ZCode           Obsidian
                 │                │                │
                 └────────────────┼────────────────┘
                                  │
                               Hooks
                                  │
                                  ▼
                       ┌─────────────────────┐
                       │      Event Bus      │
                       └──────────┬──────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │      Inbox      │
                         └────────┬────────┘
                                  │
                                  ▼
                       ┌─────────────────────┐
                       │ Knowledge Pipeline  │
                       │                     │
                       │ Extract             │
                       │ Classify            │
                       │ Deduplicate         │
                       │ Relation            │
                       │ Validate            │
                       └──────────┬──────────┘
                                  │
                 ┌────────────────┼────────────────┐
                 │                │                │
                 ▼                ▼                ▼
             Markdown           SQLite         Graph
                 │                │                │
                 └────────────────┼────────────────┘
                                  │
                                  ▼
                            Learning Engine
                                  │
                     ┌────────────┼────────────┐
                     ▼            ▼            ▼
                   错题          掌握度        复习
```

------

# 5. 技术栈

## 5.1 基础

| 技术         | 用途                  |
| ------------ | --------------------- |
| Python       | 核心开发语言          |
| Python 3.12+ | 运行环境              |
| uv           | Python 项目及依赖管理 |
| Git          | 版本管理              |
| Markdown     | 核心知识资产          |
| YAML         | 分类和配置            |

------

## 5.2 Backend

| 技术        | 用途                 |
| ----------- | -------------------- |
| FastAPI     | Web API              |
| Typer       | CLI                  |
| Pydantic    | 数据模型和结构化输出 |
| SQLAlchemy  | ORM                  |
| SQLite      | 本地数据库           |
| SQLite FTS5 | 全文搜索             |
| Jinja2      | Markdown 模板        |

------

## 5.3 Knowledge Graph

第一阶段：

```text
NetworkX
```

输出：

```text
GraphML
JSON
```

第二阶段可以支持：

```text
Neo4j
```

但不是第一阶段必须组件。

------

## 5.4 AI

采用 OpenAI Compatible API。

支持：

```text
OpenAI
DeepSeek
GLM
Qwen
其他兼容 OpenAI API 的模型
```

模型配置统一抽象：

```yaml
llm:
  provider: openai-compatible

  base_url: ""

  model: ""

  temperature: 0.1
```

------

## 5.5 Frontend

第一阶段：

```text
Obsidian
```

第二阶段：

```text
FastAPI
+
Jinja2 / HTMX
```

第三阶段再考虑：

```text
React
Vue
```

不建议第一阶段直接上 React。

------

# 6. 项目目录结构

```text
jiangsu-gwy-wiki/
│
├── README.md
├── PROJECT_PLAN.md
├── AGENTS.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .gitignore
│
├── .codex/
│   ├── config.toml
│   └── hooks/
│       ├── session_start.py
│       ├── prompt_submit.py
│       ├── stop.py
│       └── event_writer.py
│
├── .zcode/
│   ├── commands/
│   ├── skills/
│   └── hooks/
│
├── app/
│   │
│   ├── main.py
│   │
│   ├── cli/
│   │   ├── main.py
│   │   ├── knowledge.py
│   │   ├── question.py
│   │   ├── review.py
│   │   ├── graph.py
│   │   └── stats.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── enums.py
│   │   ├── exceptions.py
│   │   └── logging.py
│   │
│   ├── models/
│   │   ├── knowledge.py
│   │   ├── question.py
│   │   ├── mistake.py
│   │   ├── relation.py
│   │   └── review.py
│   │
│   ├── collector/
│   │   ├── base.py
│   │   ├── codex.py
│   │   ├── zcode.py
│   │   ├── markdown.py
│   │   └── session.py
│   │
│   ├── extractor/
│   │   ├── knowledge.py
│   │   ├── category.py
│   │   ├── relation.py
│   │   ├── duplicate.py
│   │   └── validator.py
│   │
│   ├── repository/
│   │   ├── markdown.py
│   │   ├── sqlite.py
│   │   └── graph.py
│   │
│   ├── graph/
│   │   ├── builder.py
│   │   ├── analyzer.py
│   │   └── exporter.py
│   │
│   ├── llm/
│   │   ├── client.py
│   │   ├── prompts.py
│   │   ├── schemas.py
│   │   └── providers.py
│   │
│   ├── learning/
│   │   ├── mastery.py
│   │   ├── review.py
│   │   ├── recommendation.py
│   │   └── statistics.py
│   │
│   └── services/
│       ├── knowledge.py
│       ├── question.py
│       ├── mistake.py
│       ├── graph.py
│       └── sync.py
│
├── taxonomy/
│   ├── taxonomy.yaml
│   ├── 行测.yaml
│   ├── 申论.yaml
│   ├── 公基.yaml
│   └── 江苏特色.yaml
│
├── knowledge/
│   ├── 行测/
│   ├── 申论/
│   ├── 公基/
│   └── 江苏特色/
│
├── questions/
│   ├── 行测/
│   ├── 申论/
│   └── 公基/
│
├── mistakes/
│   ├── 行测/
│   ├── 申论/
│   └── 公基/
│
├── sources/
│   ├── inbox/
│   ├── conversations/
│   ├── materials/
│   └── imports/
│
├── graph/
│   ├── knowledge.json
│   └── knowledge.graphml
│
├── data/
│   └── knowledge.db
│
├── templates/
│   ├── knowledge.md.j2
│   ├── question.md.j2
│   └── mistake.md.j2
│
├── scripts/
│   ├── init_db.py
│   ├── rebuild_index.py
│   ├── rebuild_graph.py
│   ├── validate.py
│   └── migrate.py
│
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

------

# 7. 知识分类体系

## 7.1 一级分类

第一阶段固定：

```text
行测
申论
公基
江苏特色
```

------

# 8. 行测分类

```text
行测
├── 言语理解与表达
│   ├── 逻辑填空
│   ├── 片段阅读
│   ├── 语句表达
│   └── 语篇阅读
│
├── 判断推理
│   ├── 图形推理
│   ├── 定义判断
│   ├── 类比推理
│   └── 逻辑判断
│
├── 数量关系
│   ├── 基础数学
│   ├── 数列
│   ├── 工程问题
│   ├── 行程问题
│   ├── 排列组合
│   ├── 概率
│   ├── 容斥
│   ├── 几何
│   ├── 经济利润
│   ├── 年龄问题
│   ├── 鸡兔同笼
│   └── 最值问题
│
├── 资料分析
│   ├── 基期量
│   ├── 现期量
│   ├── 增长量
│   ├── 增长率
│   ├── 比重
│   ├── 平均数
│   ├── 倍数
│   ├── 百分点
│   ├── 隔年增长
│   ├── 混合增长率
│   └── 综合分析
│
└── 常识判断
    ├── 政治
    ├── 法律
    ├── 经济
    ├── 历史
    ├── 地理
    ├── 科技
    ├── 文化
    └── 江苏省情
```

------

# 9. 申论分类

```text
申论
├── 归纳概括
├── 综合分析
├── 提出对策
├── 应用文
├── 大作文
├── 公文写作
├── 材料阅读
├── 答题结构
├── 答题语言
└── 热点分析
```

------

# 10. 公基分类

```text
公基
├── 政治
├── 法律
├── 经济
├── 管理
├── 历史
├── 地理
├── 科技
├── 文化
├── 公文
└── 行政管理
```

------

# 11. 江苏特色

```text
江苏特色
├── 江苏省情
├── 江苏历史
├── 江苏文化
├── 江苏经济
├── 江苏政治
├── 江苏地理
├── 江苏产业
├── 江苏城市
├── 江苏发展战略
├── 江苏政策
└── 江苏时政
```

分类体系应该允许后期扩展。

------

# 12. 知识点模型

核心实体：

```text
Knowledge
```

字段：

```text
id
title
slug
category
type
summary
content
difficulty
importance
status
tags
source
created_at
updated_at
generated_by
verified
confidence
```

------

# 13. Knowledge Markdown 标准

每个知识点使用 Frontmatter。

示例：

```yaml
---
id: xingce-ziliao-zengzhanglv
title: 增长率
category:
  - 行测
  - 资料分析
  - 增长
type: concept
difficulty: 2
importance: 5
status: published

tags:
  - 资料分析
  - 增长率
  - 基期量
  - 现期量

verified: false
confidence: 0.92

created_at: 2026-08-11
updated_at: 2026-08-11

related:
  - 增长量
  - 基期量
  - 现期量
---
```

正文：

```markdown
# 增长率

## 1. 定义

...

## 2. 核心公式

...

## 3. 常见题型

...

## 4. 解题技巧

...

## 5. 易错点

...

## 6. 典型例题

...

## 7. 关联知识

- [[增长量]]
- [[基期量]]
- [[现期量]]

## 8. 复习记录

...
```

------

# 14. 知识类型

```text
concept
formula
method
rule
theory
fact
law
policy
example
trick
mistake
summary
```

例如：

```text
增长率
→ concept

增长率公式
→ formula

截位直除
→ method

行政处罚法相关规定
→ law

江苏省政策
→ policy
```

------

# 15. 知识状态

```text
captured
candidate
reviewing
published
verified
deprecated
```

生命周期：

```text
captured
   ↓
candidate
   ↓
reviewing
   ↓
published
   ↓
verified
```

错误知识：

```text
deprecated
```

------

# 16. Knowledge Candidate

AI 不直接创建正式知识。

先生成：

```text
KnowledgeCandidate
```

示例：

```json
{
  "title": "增长率",
  "category": [
    "行测",
    "资料分析",
    "增长"
  ],
  "type": "concept",
  "summary": "...",
  "core_points": [],
  "formulas": [],
  "common_mistakes": [],
  "related_knowledge": [],
  "prerequisites": [],
  "confidence": 0.91
}
```

通过验证后生成 Markdown。

------

# 17. 知识关系模型

支持：

```text
related
prerequisite
successor
similar
contrast
belongs_to
tested_by
derived_from
caused_by
```

示例：

```text
增长率
 ├── prerequisite → 基期量
 ├── prerequisite → 现期量
 ├── related → 增长量
 ├── contrast → 百分点
 └── tested_by → 2025江苏省考资料分析第X题
```

------

# 18. 知识图谱

第一阶段：

```text
NetworkX
```

节点：

```text
Knowledge
Question
Mistake
Category
Source
```

边：

```text
RELATED
PREREQUISITE
SIMILAR
CONTRAST
BELONGS_TO
TESTED_BY
SOURCE_FROM
```

------

# 19. 题目模型

题目：

```text
Question
```

字段：

```text
id
year
province
subject
module
category
question_type
difficulty
content
answer
analysis
source
```

目录：

```text
questions/
└── 行测/
    └── 资料分析/
        └── 2025/
            └── 001.md
```

------

# 20. 错题模型

```text
Mistake
```

字段：

```text
id
question_id
knowledge_id
mistake_type
reason
correct_method
created_at
review_count
resolved
```

错误类型：

```text
concept_error
formula_error
calculation_error
reading_error
logic_error
careless
time_management
unknown
```

------

# 21. 学习掌握度

每个知识点维护：

```yaml
mastery:
  score: 0.72
  confidence: 0.81
  review_count: 4
  mistake_count: 2
  correct_count: 8
  last_review: 2026-08-11
```

掌握度不是永久值。

随着：

```text
做题
错误
复习
再次正确
```

动态变化。

------

# 22. Inbox 机制

所有自动采集内容首先进入：

```text
sources/inbox/
```

例如：

```text
sources/inbox/
├── 20260811-001.json
├── 20260811-002.json
└── 20260811-003.json
```

格式：

```json
{
  "event_id": "20260811-001",
  "source": "codex",
  "session_id": "...",
  "timestamp": "...",
  "content": "...",
  "status": "pending"
}
```

------

# 23. Codex Hook

Codex Hook 只负责：

```text
监听
 ↓
采集
 ↓
写入 Event
```

不负责：

```text
LLM分析
数据库写入
知识分类
```

这样保证 Codex 不被知识系统拖慢。

------

# 24. ZCode Hook

ZCode 采用同样的事件格式：

```text
ZCode
 ↓
Hook
 ↓
KnowledgeEvent
```

最终：

```text
Codex Event
ZCode Event
Manual Event
Markdown Event
       ↓
统一 Event Pipeline
```

------

# 25. Event 模型

```json
{
  "event_id": "...",
  "source": "codex",
  "event_type": "session_end",
  "session_id": "...",
  "timestamp": "...",
  "content": "...",
  "metadata": {}
}
```

支持：

```text
session_start
prompt_submit
session_end
manual_import
markdown_update
question_created
mistake_created
```

------

# 26. Knowledge Pipeline

核心流水线：

```text
Event
 ↓
Preprocessor
 ↓
Knowledge Extractor
 ↓
Category Classifier
 ↓
Duplicate Detector
 ↓
Relation Extractor
 ↓
Validator
 ↓
Markdown Generator
 ↓
SQLite Index
 ↓
Graph Builder
```

------

# 27. 知识提取

AI 从：

```text
Codex 对话
ZCode 对话
学习笔记
错题分析
资料
Markdown
```

中提取：

```text
知识点
定义
公式
方法
易错点
例题
关联关系
```

------

# 28. 分类器

分类器优先级：

```text
规则
 ↓
关键词
 ↓
已有知识相似度
 ↓
LLM
```

不要所有分类都调用 LLM。

------

# 29. 去重机制

判断：

```text
标题相似
内容相似
向量相似
关系相似
```

如果发现：

```text
增长率
增长率计算
增长率公式
```

可能属于同一知识簇。

系统应该：

```text
建议合并
```

而不是自动创建 3 个知识点。

------

# 30. 知识合并

系统支持：

```bash
gwyiki knowledge merge A B
```

合并后：

```text
A
B
 ↓
C
```

旧文档：

```text
deprecated
```

并保留 Git 历史。

------

# 31. 搜索

第一阶段：

```text
SQLite FTS5
```

支持：

```bash
gwyiki search "增长率"
```

后续支持：

```text
关键词搜索
标签搜索
分类搜索
全文搜索
模糊搜索
语义搜索
```

------

# 32. RAG

第二阶段加入 RAG。

流程：

```text
用户问题
 ↓
检索相关知识
 ↓
知识图谱扩展
 ↓
组合上下文
 ↓
LLM
 ↓
回答
```

例如：

> 江苏省考资料分析增长率有哪些常见陷阱？

系统可以检索：

```text
增长率
增长量
基期量
现期量
百分点
混合增长率
```

然后生成答案。

------

# 33. Graph RAG

进一步：

```text
Query
 ↓
Knowledge Search
 ↓
Graph Traversal
 ↓
Related Knowledge
 ↓
Question
 ↓
Mistake
 ↓
LLM
```

最终回答不仅来自文档，还来自知识关系。

------

# 34. CLI 设计

主命令：

```bash
gwyiki
```

------

## 初始化

```bash
gwyiki init
```

------

## 创建知识

```bash
gwyiki knowledge add
```

------

## 搜索

```bash
gwyiki search "增长率"
```

------

## 查看知识

```bash
gwyiki knowledge show growth-rate
```

------

## 建立关系

```bash
gwyiki relation add growth-rate growth-amount related
```

------

## 构建图谱

```bash
gwyiki graph build
```

------

## 查看图谱

```bash
gwyiki graph show growth-rate
```

------

## 导入资料

```bash
gwyiki import ./sources/materials
```

------

## 处理 Inbox

```bash
gwyiki inbox process
```

------

## 检查知识库

```bash
gwyiki validate
```

------

## 重建索引

```bash
gwyiki rebuild
```

------

## 统计

```bash
gwyiki stats
```

------

# 35. Web UI

第二阶段提供：

```text
Dashboard
Knowledge
Question
Mistake
Graph
Review
Search
Inbox
Settings
```

------

# 36. Dashboard

展示：

```text
知识点数量
题目数量
错题数量
知识关系
待审核知识
掌握度
近期新增知识
近期错误
今日复习
```

------

# 37. Knowledge 页面

支持：

```text
知识搜索
分类过滤
标签过滤
难度过滤
掌握度过滤
状态过滤
```

------

# 38. Graph 页面

显示：

```text
当前知识点
 ↓
前置知识
 ↓
关联知识
 ↓
相似知识
 ↓
对应题目
 ↓
错题
```

------

# 39. Review Engine

每天根据：

```text
掌握度
错误次数
最后复习时间
知识重要度
知识难度
考试频率
```

计算：

```text
今日复习列表
```

------

# 40. 推荐算法

第一阶段规则算法：

```text
review_score =
    importance
    × weakness
    × overdue
    × mistake_factor
```

第二阶段：

```text
Spaced Repetition
```

第三阶段：

```text
AI Recommendation
```

------

# 41. AGENTS.md

项目必须维护：

```text
AGENTS.md
```

内容包括：

```text
项目目标
目录规范
Markdown规范
知识分类规范
知识命名规范
AI输出规范
禁止修改规则
审核规则
测试规则
Git规范
```

Codex 与 ZCode 均遵守该文件。

------

# 42. AI Skill

项目提供：

```text
knowledge-extractor
knowledge-reviewer
knowledge-classifier
knowledge-graph-builder
mistake-analyzer
review-planner
```

------

# 43. Knowledge Extractor Skill

职责：

```text
从对话中提取考公知识
```

输出：

```text
KnowledgeCandidate
```

------

# 44. Knowledge Reviewer Skill

职责：

```text
检查知识是否：
正确
重复
分类合理
结构完整
存在事实风险
```

------

# 45. Knowledge Graph Skill

职责：

```text
发现知识之间的关系
```

------

# 46. Mistake Analyzer Skill

职责：

分析：

```text
为什么错
错在哪个知识点
属于什么错误类型
如何避免
```

------

# 47. Review Planner Skill

根据：

```text
掌握度
错题
重要度
复习时间
```

生成：

```text
今日学习计划
```

------

# 48. 自动化规则

Hook 只做：

```text
采集
```

Worker 做：

```text
分析
```

Repository 做：

```text
保存
```

Graph Builder 做：

```text
关系
```

Review Engine 做：

```text
复习
```

职责必须分离。

------

# 49. 数据库设计

核心表：

```text
knowledge
knowledge_relation
category
question
mistake
review_record
source
event
tag
knowledge_tag
```

------

# 50. knowledge

```text
id
slug
title
type
summary
category_id
difficulty
importance
status
verified
confidence
file_path
created_at
updated_at
```

------

# 51. knowledge_relation

```text
id
source_id
target_id
relation_type
confidence
created_at
```

------

# 52. question

```text
id
year
province
subject
module
type
difficulty
content
answer
analysis
file_path
created_at
```

------

# 53. mistake

```text
id
question_id
knowledge_id
mistake_type
reason
correction
resolved
created_at
```

------

# 54. review_record

```text
id
knowledge_id
review_date
result
confidence
duration
created_at
```

------

# 55. event

```text
id
event_id
source
event_type
session_id
content
status
created_at
processed_at
```

------

# 56. 数据一致性

Markdown 是：

```text
Source of Truth
```

SQLite 是：

```text
Index
```

如果出现：

```text
Markdown
≠
SQLite
```

执行：

```bash
gwyiki rebuild
```

重新建立数据库。

因此数据库损坏不会导致知识丢失。

------

# 57. Git 策略

知识库必须 Git 管理。

推荐：

```text
main
```

作为稳定知识库。

AI 自动生成内容：

```text
knowledge/auto/
```

或者：

```text
candidate branch
```

人工审核后合并。

------

# 58. Commit 规范

例如：

```text
knowledge: add growth rate
knowledge: update percentage point
question: add js2025-001
mistake: add growth-rate mistake
taxonomy: update data-analysis
graph: rebuild relations
```

------

# 59. 自动质量检查

执行：

```bash
gwyiki validate
```

检查：

```text
Markdown Frontmatter
知识 ID
重复标题
孤立知识
无效链接
不存在的关系
分类是否合法
必填字段
Graph 一致性
```

------

# 60. 测试体系

## Unit Test

测试：

```text
分类器
去重
关系
Markdown
数据库
掌握度
```

------

## Integration Test

测试：

```text
Hook
 ↓
Event
 ↓
Pipeline
 ↓
Knowledge
```

------

## E2E

模拟：

```text
Codex Session
 ↓
Hook
 ↓
Inbox
 ↓
LLM Mock
 ↓
Knowledge
 ↓
Graph
```

------

# 61. 日志

统一：

```text
logs/
├── app.log
├── hook.log
├── extractor.log
└── error.log
```

日志不要进入知识库。

------

# 62. 配置

统一：

```text
config/
├── config.yaml
├── llm.yaml
└── taxonomy.yaml
```

敏感信息：

```text
.env
```

例如：

```env
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
```

禁止提交 Git。

------

# 63. 安全设计

AI 不能默认执行：

```text
删除知识
删除数据库
修改 taxonomy
批量移动知识
```

危险操作必须：

```text
人工确认
```

------

# 64. AI 操作权限

权限分为：

```text
READ
WRITE_CANDIDATE
WRITE_KNOWLEDGE
UPDATE_RELATION
DELETE
ADMIN
```

默认 Agent：

```text
READ
WRITE_CANDIDATE
UPDATE_RELATION
```

正式删除：

```text
ADMIN
```

------

# 65. 性能目标

第一阶段：

```text
知识点：10,000+
题目：100,000+
关系：100,000+
```

SQLite 应能够满足个人使用。

------

# 66. 可扩展性

未来支持：

```text
SQLite
 ↓
PostgreSQL
```

以及：

```text
NetworkX
 ↓
Neo4j
```

搜索：

```text
SQLite FTS5
 ↓
Qdrant
```

不修改上层业务接口。

------

# 67. 多设备同步

第一阶段：

```text
Git
+
Obsidian Sync / Syncthing / 云盘
```

推荐知识资产：

```text
Markdown
```

进行同步。

数据库：

```text
data/knowledge.db
```

可以本地重新生成。

因此：

> **不要把 SQLite 当成需要跨设备同步的核心资产。**

------

# 68. 数据恢复

只需要：

```bash
git clone
```

然后：

```bash
gwyiki rebuild
```

即可恢复：

```text
Markdown
 ↓
SQLite
 ↓
Graph
 ↓
Search Index
```

------

# 69. 项目开发阶段

## Phase 0：项目初始化

目标：

```text
Python
uv
Git
目录
配置
CLI
```

------

## Phase 1：知识库核心

实现：

```text
Knowledge
Category
Markdown
SQLite
CRUD
Search
```

------

## Phase 2：知识关系

实现：

```text
Relation
NetworkX
Graph
Obsidian Links
```

------

## Phase 3：AI Pipeline

实现：

```text
Extractor
Classifier
Duplicate
Relation
Validator
```

------

## Phase 4：Codex

实现：

```text
Hooks
Event
Inbox
Worker
```

------

## Phase 5：ZCode

实现：

```text
Hooks
Skills
Commands
AGENTS.md
```

------

## Phase 6：题库

实现：

```text
Question
Answer
Analysis
Knowledge Relation
```

------

## Phase 7：错题

实现：

```text
Mistake
Mistake Analyzer
Knowledge Feedback
```

------

## Phase 8：掌握度

实现：

```text
Mastery
Review
Recommendation
```

------

## Phase 9：Web UI

实现：

```text
Dashboard
Knowledge
Question
Mistake
Graph
Review
```

------

## Phase 10：RAG

实现：

```text
Vector Search
Graph RAG
AI Tutor
```

------

# 70. MVP 范围

第一版绝对不要做：

```text
Web UI
Neo4j
Qdrant
复杂推荐算法
复杂用户系统
```

MVP 只做：

```text
Markdown
SQLite
Taxonomy
Knowledge CRUD
Search
Graph
Inbox
LLM Extractor
Codex Hook
ZCode Hook
CLI
```

------

# 71. MVP 成功标准

执行：

```bash
gwyiki init
```

成功。

然后：

```bash
gwyiki knowledge add
```

能够创建：

```text
knowledge/行测/资料分析/增长/增长率.md
```

然后：

```bash
gwyiki search "增长率"
```

能够搜索。

然后：

```bash
gwyiki graph build
```

能够生成知识图谱。

最后：

```text
Codex
 ↓
Hook
 ↓
Inbox
 ↓
AI
 ↓
Markdown
```

完整跑通。

------

# 72. 第一条完整自动化链路

最终 MVP 必须能够完成：

```text
用户在 Codex 中询问：

“江苏省考资料分析中，
增长率和增长量有什么区别？”
```

↓

Codex 正常回答。

↓

Session Stop Hook：

```text
捕获本次对话
```

↓

生成：

```text
sources/inbox/20260811-001.json
```

↓

Worker：

```text
Knowledge Extractor
```

↓

发现：

```text
增长率
增长量
基期量
现期量
```

↓

分类：

```text
行测
└── 资料分析
    └── 增长
```

↓

查重：

```text
增长率.md
是否存在？
```

↓

如果不存在：

```text
创建
```

↓

如果存在：

```text
生成更新建议
```

↓

建立：

```text
增长率
   ↓ related
增长量
```

↓

SQLite 更新。

↓

Graph 更新。

↓

Obsidian 自动看到：

```text
[[增长率]]
[[增长量]]
```

------

# 73. 未来高级能力

## AI Tutor

可以问：

```text
“给我讲一下增长率”
```

AI 基于你的知识库回答。

------

## Weakness Analysis

```text
分析我最近一个月的错题，
找出最薄弱的10个知识点。
```

------

## Knowledge Gap

发现：

```text
你经常错：

增长量
增长率
混合增长率
```

系统推断：

```text
可能缺少：
“增长关系体系”
```

自动生成：

```text
知识补全建议
```

------

## Exam Simulation

根据：

```text
掌握度
错误记录
考试频率
知识重要度
```

生成：

```text
个性化练习题
```

------

# 74. 最终产品能力矩阵

| 能力            | MVP  | V1   | V2   |
| --------------- | ---- | ---- | ---- |
| Markdown 知识库 | ✅    | ✅    | ✅    |
| 分类体系        | ✅    | ✅    | ✅    |
| SQLite          | ✅    | ✅    | ✅    |
| 搜索            | ✅    | ✅    | ✅    |
| Knowledge Graph | ✅    | ✅    | ✅    |
| Codex Hook      | ✅    | ✅    | ✅    |
| ZCode Hook      | ✅    | ✅    | ✅    |
| AI 知识提取     | ✅    | ✅    | ✅    |
| 自动分类        | ✅    | ✅    | ✅    |
| AI 去重         | ✅    | ✅    | ✅    |
| 题库            | ❌    | ✅    | ✅    |
| 错题            | ❌    | ✅    | ✅    |
| 掌握度          | ❌    | ✅    | ✅    |
| 复习系统        | ❌    | ✅    | ✅    |
| Web UI          | ❌    | ✅    | ✅    |
| RAG             | ❌    | ❌    | ✅    |
| Graph RAG       | ❌    | ❌    | ✅    |
| AI Tutor        | ❌    | ❌    | ✅    |
| 个性化出题      | ❌    | ❌    | ✅    |

------

# 75. 开发优先级

优先级严格按照：

```text
P0
知识资产
```

↓

```text
P0
Markdown
SQLite
Taxonomy
```

↓

```text
P0
Knowledge Pipeline
```

↓

```text
P0
Codex / ZCode Hook
```

↓

```text
P1
Question / Mistake
```

↓

```text
P1
Mastery / Review
```

↓

```text
P2
Web UI
```

↓

```text
P2
RAG
```

↓

```text
P3
Graph RAG / AI Tutor
```

------

# 76. 第一阶段验收标准

必须满足：

### A. 创建知识

```bash
gwyiki knowledge add "增长率"
```

生成合法 Markdown。

### B. 搜索

```bash
gwyiki search "增长率"
```

能够找到知识。

### C. 分类

知识自动进入：

```text
行测/资料分析/增长
```

### D. 关系

能够建立：

```text
增长率 → 增长量
```

### E. 图谱

能够生成：

```text
graph/knowledge.graphml
```

### F. Hook

Codex / ZCode 对话结束后能够产生：

```text
sources/inbox/*.json
```

### G. AI

能够：

```text
Inbox
 ↓
KnowledgeCandidate
```

### H. 持久化

最终知识保存为 Markdown。

### I. 可恢复

删除：

```text
data/knowledge.db
```

执行：

```bash
gwyiki rebuild
```

能够恢复。

------

# 77. 项目长期目标

最终项目应该从：

```text
Markdown知识库
```

逐步进化为：

```text
江苏省考个人知识操作系统
```

最终结构：

```text
                   江苏省考 AI OS
                         │
        ┌────────────────┼────────────────┐
        │                │                │
     Knowledge        Question          Mistake
        │                │                │
        └────────────────┼────────────────┘
                         │
                    Knowledge Graph
                         │
              ┌──────────┴──────────┐
              │                     │
           Mastery                RAG
              │                     │
           Review                AI Tutor
              │                     │
              └──────────┬──────────┘
                         │
                    Personalized
                      Learning
```

最终形成：

> **知识 → 题目 → 错题 → 掌握度 → 复习 → AI 辅导 → 新知识**

的完整闭环。

------

# 78. 项目最重要的三个资产

整个项目长期维护时，只需要记住三个核心资产：

```text
① knowledge/
```

真正的知识。

```text
② taxonomy/
```

知识体系。

```text
③ graph/
```

知识关系。

其他：

```text
SQLite
AI
Hook
Web
RAG
```

都是围绕这三个资产服务的。

------

# 79. 最终原则

这个项目开发过程中始终遵循：

```text
知识 > 功能
Markdown > Database
稳定分类 > AI自由分类
AI辅助 > AI接管
自动采集 > 手工整理
关系 > 文件夹
学习反馈 > 单纯笔记
长期演进 > 一次性完成
```

最终不是为了做一个漂亮的知识库。

而是为了建立一个：

> **能够随着备考过程持续自动成长，并且越来越了解你的江苏省考知识体系、薄弱环节和学习状态的个人 AI 学习系统。**

------

# 80. 第一版开发任务清单

## Milestone 1

```text
[ ] 初始化 Python 项目
[ ] 配置 uv
[ ] 配置 pyproject.toml
[ ] 创建 CLI
[ ] 创建 SQLite
[ ] 创建 Knowledge Model
[ ] 创建 Category Model
[ ] 创建 Relation Model
[ ] 创建 taxonomy.yaml
[ ] 创建 Markdown Template
```

## Milestone 2

```text
[ ] Knowledge CRUD
[ ] Markdown Repository
[ ] SQLite Repository
[ ] FTS5 Search
[ ] Graph Builder
[ ] Graph Export
[ ] Validate
```

## Milestone 3

```text
[ ] LLM Client
[ ] Knowledge Extractor
[ ] Category Classifier
[ ] Duplicate Detector
[ ] Relation Extractor
[ ] Candidate Validator
```

## Milestone 4

```text
[ ] Inbox
[ ] Event Model
[ ] Codex Hook
[ ] ZCode Hook
[ ] Background Worker
```

## Milestone 5

```text
[ ] Question
[ ] Mistake
[ ] Review
[ ] Mastery
```

## Milestone 6

```text
[ ] Web Dashboard
[ ] Graph UI
[ ] Search UI
[ ] Review UI
```

## Milestone 7

```text
[ ] RAG
[ ] Graph RAG
[ ] AI Tutor
[ ] Personalized Review
[ ] Personalized Question Generation
```

------

# 81. 第一阶段最终交付物

第一阶段结束后，项目应该具备：

```text
jiangsu-gwy-wiki/
│
├── 可运行 Python 项目
├── CLI
├── SQLite
├── Markdown 知识库
├── 江苏省考分类树
├── Knowledge Model
├── Relation Model
├── Knowledge Graph
├── AI Knowledge Extractor
├── Inbox
├── Codex Hook
├── ZCode Hook
├── AGENTS.md
├── Skills
├── Commands
├── 自动验证
├── 自动索引
└── 完整测试
```

并能够真正实现：

```text
                    ┌──────────────┐
                    │    Codex     │
                    └──────┬───────┘
                           │
                         Hook
                           │
                    ┌──────▼───────┐
                    │     Inbox    │
                    └──────┬───────┘
                           │
                         AI
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
           提取知识       自动分类       建立关系
              │            │            │
              └────────────┼────────────┘
                           ▼
                    ┌──────────────┐
                    │   Markdown   │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
           Obsidian      SQLite       Graph
```

**这个闭环跑通以后，再往上叠加题库、错题、掌握度和 RAG。**