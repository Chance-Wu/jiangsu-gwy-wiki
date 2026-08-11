# 配置与 AI 集成

## 一、配置文件总览

| 文件 | 说明 | 是否提交 Git |
| --- | --- | --- |
| `config/config.yaml` | 应用配置（路径、日志级别） | ✅ |
| `.env` | LLM 密钥等敏感配置 | ❌（已 gitignore） |
| `.env.example` | 环境变量示例 | ✅ |
| `taxonomy/*.yaml` | 分类体系（稳定，顶层固定） | ✅ |
| `.codex/config.toml` | Codex Hook 配置 | ✅ |
| `.zcode/config.json` | ZCode Hook 配置 | ✅ |

## 二、LLM 配置（可选，默认离线可用）

未配置 LLM 时，分类、查重、提取全部走**规则实现**，知识库功能完整可用。

启用 LLM 后，提取/分类/关系建议自动升级为 AI 驱动。

```bash
cp .env.example .env
```

编辑 `.env`：

```env
LLM_ENABLED=true
LLM_BASE_URL=https://api.deepseek.com/v1     # 按提供商填写
LLM_API_KEY=sk-xxxxxxxx
LLM_MODEL=deepseek-chat
LLM_TEMPERATURE=0.1
```

支持的提供商（OpenAI 兼容接口，第 5.4 节）：

| 提供商 | LLM_BASE_URL | 示例模型 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| GLM（智谱） | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` |
| Qwen（通义） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |

验证：`gwyiki stats` 中「LLM」一栏会显示提供商与模型。

## 三、Codex Hook（自动采集对话）

`.codex/config.toml` 已配置 3 个 Hook：会话开始 / 提问 / 结束。

```toml
[hooks]
session_start = "uv run --quiet python .codex/hooks/session_start.py"
prompt_submit = "uv run --quiet python .codex/hooks/prompt_submit.py"
stop = "uv run --quiet python .codex/hooks/stop.py"
```

工作方式：

1. 在项目目录用 Codex 讨论考公问题
2. 会话结束时 `stop` Hook 读取 transcript，写入 `sources/inbox/YYYYMMDD-NNN.json`
3. 执行 `gwyiki inbox process` 提取知识

> Hook 只做采集（第 23 节），不做任何分析，不会拖慢 Codex；任何异常都静默退出（exit 0）。
> 所有 Hook 脚本启动时会 `chdir` 到项目根目录，因此**与进程当前目录无关**，在任何工作目录下被拉起都能正确写入 `sources/inbox/`。

手动测试 Hook：

```bash
echo '{"hook_event_name":"Stop","session_id":"demo","prompt":"什么是增长率？"}' \
  | uv run python .codex/hooks/stop.py
ls sources/inbox/
```

## 四、ZCode Hook

`.zcode/config.json` 已配置 `SessionStart` / `UserPromptSubmit` / `Stop` 三个事件，与 Codex 采用相同事件格式（第 24 节），事件统一进入 Inbox。

Hook 使用 `${ZCODE_PROJECT_DIR}` 模板变量与项目内 `.venv/bin/python` 的**绝对路径**调用，不依赖进程当前目录，也不依赖 PATH 中的 `uv`（规避了 GUI 应用环境变量缺失问题）。

**验证 ZCode Hook 是否生效**（按顺序）：

```bash
# 1. 会话中随便说一句话后，检查是否生成新事件（source 应为 zcode）
ls -lt sources/inbox/ | head
gwyiki inbox list --status pending

# 2. 查看 hook.log 的触发留痕（每触发一次会记录 "hook fired"）
tail -f logs/hook.log

# 3. 手动模拟一次触发
echo '{"hook_event_name":"UserPromptSubmit","prompt":"测试","session_id":"x"}' \
  | .venv/bin/python .zcode/hooks/prompt_submit.py
```

> ⚠️ 修改 `.zcode/config.json` 后需**重启 ZCode 或重新打开工作区**才会重新加载 Hook 配置。

## 五、Obsidian 集成

项目根目录本身就是 Obsidian 仓库：

1. Obsidian「打开文件夹作为仓库」→ 选择项目根目录
2. 浏览 `knowledge/`：每个知识点一个文件，frontmatter 为结构化元数据
3. 正文中的 `[[增长率]]` 双链可直接跳转
4. 图谱可用 Obsidian 自带 Graph view 或 `graph/knowledge.graphml`（Gephi 打开）
5. 复习记录等变更后，`gwyiki rebuild` 同步索引

## 六、多设备同步与备份（第 67/68 节）

```text
方案：Git（知识资产）+ 云盘/Obsidian Sync（可选）
```

- **必须同步**：`knowledge/`、`taxonomy/`、`questions/`、`mistakes/`、`sources/`、`graph/`
- **不需要同步**：`data/knowledge.db`（本地重建）、`logs/`、`.env`
- 新设备恢复：`git clone` → `uv sync` → `gwyiki rebuild`，全库（含掌握度）即恢复

## 七、分类体系维护

```bash
gwyiki taxonomy list        # 查看
gwyiki taxonomy show 行测    # 展开
```

- 一级分类（行测/申论/公基/江苏特色）**固定**，禁止修改（第 3.5 节）
- 扩展分类：编辑 `taxonomy/<科目>.yaml` 的 `tree:` 在既有节点下新增，然后 `gwyiki rebuild`
- AI 只能「建议新增分类」，不能自动改顶层

## 八、AI 操作权限（第 64 节）

| 操作 | 默认 Agent 权限 |
| --- | --- |
| 读取知识 | ✅ READ |
| 写入候选（candidate） | ✅ WRITE_CANDIDATE |
| 更新关系 | ✅ UPDATE_RELATION |
| 正式写入知识 | ❌（需人工执行 CLI） |
| 删除知识 / 数据库 / 分类 | ❌ ADMIN，人工确认 |
