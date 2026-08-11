"""gwyiki —— 江苏省考 AI 知识库 CLI（PROJECT_PLAN.md 第 34 节）。"""

from __future__ import annotations

import shutil
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from app import __version__
from app.cli import graph as graph_cmd
from app.cli import knowledge as knowledge_cmd
from app.cli import mistake as mistake_cmd
from app.cli import question as question_cmd
from app.cli import review as review_cmd
from app.cli import stats as stats_cmd
from app.core.config import get_settings
from app.core.enums import EventSource, EventStatus, EventType, RelationType
from app.core.exceptions import GwyikiError
from app.models.event import KnowledgeEvent
from app.repository.sqlite import SqliteRepository
from app.services.graph import GraphService
from app.services.knowledge import KnowledgeService
from app.services.sync import InboxService
from app.services.taxonomy import TaxonomyStore

app = typer.Typer(
    name="gwyiki",
    help="江苏省考 AI 知识库：Markdown 知识资产 + SQLite 索引 + 知识图谱 + AI 提取",
    no_args_is_help=True,
)

console = Console()

app.add_typer(knowledge_cmd.app, name="knowledge", help="知识点管理")
app.add_typer(graph_cmd.app, name="graph", help="知识图谱")
app.add_typer(question_cmd.app, name="question", help="题库")
app.add_typer(mistake_cmd.app, name="mistake", help="错题")
app.add_typer(review_cmd.app, name="review", help="复习与掌握度")


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"gwyiki {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(None, "--version", callback=_version_callback, is_eager=True, help="显示版本"),
):
    """江苏省考 AI 知识库"""


# ---------- 初始化 ----------

@app.command("init")
def init_cmd(
    force: bool = typer.Option(False, "--force", help="覆盖已有配置"),
):
    """初始化项目：目录 / 配置 / 分类 / 数据库 / 图谱（验收 A）"""
    settings = get_settings()
    for rel in [
        settings.knowledge_dir,
        settings.questions_dir,
        settings.mistakes_dir,
        settings.taxonomy_dir,
        settings.sources_dir,
        settings.inbox_dir,
        settings.graph_dir,
        settings.data_dir,
        settings.templates_dir,
        settings.logs_dir,
    ]:
        settings.abs_path(rel).mkdir(parents=True, exist_ok=True)

    # .env（不存在时从示例复制）
    env_path = settings.root / ".env"
    if not env_path.exists():
        example = settings.root / ".env.example"
        if example.exists():
            shutil.copy(example, env_path)
            console.print("[green]已创建 .env[/green]（从 .env.example，请按需填写 LLM 配置）")

    # 分类体系校验 + 数据库 + 图谱
    store = TaxonomyStore(settings)
    db = SqliteRepository(settings)
    GraphService(db, store, settings).build()

    console.print("[green]初始化完成[/green]")
    console.print(f"  知识目录: knowledge/（{settings.abs_path(settings.knowledge_dir)}）")
    console.print(f"  数据库: data/knowledge.db")
    console.print(f"  分类节点: {len(store.categories)}")
    console.print(f"  图谱: graph/knowledge.json + graph/knowledge.graphml")
    console.print("  下一步: gwyiki knowledge add \"增长率\"")


# ---------- 搜索（第 31 节） ----------

@app.command("search")
def search_cmd(
    query: str = typer.Argument(..., help="搜索关键词，例如 增长率"),
    limit: int = typer.Option(20, "--limit", min=1, max=100),
):
    """全文搜索（SQLite FTS5，不可用时回退 LIKE）"""
    results = KnowledgeService().search(query, limit=limit)
    if not results:
        console.print(f"[yellow]未找到与「{query}」相关的知识[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"搜索「{query}」（{len(results)} 条）")
    table.add_column("标题", style="bold")
    table.add_column("分类")
    table.add_column("状态")
    table.add_column("文件")
    for k in results:
        table.add_row(k.title, k.category_path or "-", k.status.value, k.file_path)
    console.print(table)


# ---------- 关系（第 17 节） ----------

relation_app = typer.Typer(help="知识关系", no_args_is_help=True)
app.add_typer(relation_app, name="relation")


@relation_app.command("add")
def relation_add(
    source: str = typer.Argument(..., help="源知识（slug/标题）"),
    target: str = typer.Argument(..., help="目标知识（slug/标题）"),
    rel_type: RelationType = typer.Argument(RelationType.RELATED, help="关系类型"),
):
    """建立关系：gwyiki relation add 增长率 增长量 related（验收 D）"""
    try:
        knowledge = KnowledgeService().add_relation(source, target, rel_type)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已建立[/green] {knowledge.title} -{rel_type.value}-> {target}")


@relation_app.command("list")
def relation_list():
    """列出全部关系"""
    relations = KnowledgeService().list_relations()
    if not relations:
        console.print("[yellow]暂无关系[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"知识关系（{len(relations)}）")
    table.add_column("源")
    table.add_column("关系")
    table.add_column("目标")
    for r in relations:
        table.add_row(r.source_id, r.relation_type.value, r.target_id)
    console.print(table)


# ---------- Inbox（第 22/25 节） ----------

inbox_app = typer.Typer(help="Inbox 事件", no_args_is_help=True)
app.add_typer(inbox_app, name="inbox")


@inbox_app.command("list")
def inbox_list(
    status: EventStatus | None = typer.Option(None, "--status", help="按状态过滤"),
):
    """列出 Inbox 事件"""
    events = InboxService().list()
    if status:
        events = [e for e in events if e.status == status]
    if not events:
        console.print("[yellow]Inbox 为空[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"Inbox 事件（{len(events)}）")
    table.add_column("event_id")
    table.add_column("来源")
    table.add_column("类型")
    table.add_column("状态")
    table.add_column("内容预览")
    for e in events:
        preview = e.content.replace("\n", " ")[:40] if e.content else e.session_id
        table.add_row(e.event_id, e.source.value, e.event_type.value, e.status.value, preview)
    console.print(table)


@inbox_app.command("process")
def inbox_process(
    event_id: list[str] = typer.Option(None, "--event", help="只处理指定事件（可重复）"),
):
    """处理 Inbox：提取 → 分类 → 查重 → 写 Markdown → 重建索引/图谱（第 72 节闭环）"""
    report = InboxService().process(event_ids=event_id or None)
    console.print(f"处理完成：共 {report.total} 个事件")
    console.print(
        f"  [green]成功 {report.processed}[/green] / [red]失败 {report.failed}[/red] / "
        f"跳过 {report.skipped} / 新建知识 [green]{report.created}[/green] / 重复 {report.duplicates}"
    )
    for detail in report.details:
        console.print(f"  · {detail}")


# ---------- 资料导入 ----------

@app.command("import")
def import_cmd(
    directory: str = typer.Argument(..., help="资料目录，例如 ./sources/materials"),
):
    """导入资料目录（.md 入库，其他归档并写事件）"""
    try:
        report = InboxService().import_materials(directory)
    except (FileNotFoundError, GwyikiError) as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"导入完成：知识 {report.imported} / 重复 {report.duplicates} / 归档 {report.archived} / 失败 {report.failed}")
    for detail in report.details:
        console.print(f"  · {detail}")


# ---------- 校验（第 59 节） ----------

@app.command("validate")
def validate_cmd(
    strict: bool = typer.Option(False, "--strict", help="存在错误时以非零退出码结束"),
):
    """自动质量检查：frontmatter / 分类 / 重复 / 链接 / 孤立知识"""
    issues = KnowledgeService().validate_all()
    if not issues:
        console.print("[green]知识库校验通过，无问题 ✓[/green]")
        raise typer.Exit(code=0)
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    infos = [i for i in issues if i.severity == "info"]
    for issue in issues:
        color = {"error": "red", "warning": "yellow", "info": "dim"}[issue.severity]
        console.print(f"[{color}]{issue}[/{color}]")
    console.print(f"共 {len(issues)} 个问题：错误 {len(errors)} / 警告 {len(warnings)} / 提示 {len(infos)}")
    if strict and errors:
        raise typer.Exit(code=1)


# ---------- 重建（第 56/68 节） ----------

@app.command("rebuild")
def rebuild_cmd():
    """从 Markdown + Inbox 重建 SQLite 索引与图谱（删除数据库后可恢复，验收 I）"""
    try:
        KnowledgeService().rebuild()
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print("[green]重建完成[/green]：SQLite 索引 + 知识图谱已从 Markdown 重新生成")


# ---------- 统计 ----------

@app.command("stats")
def stats_alias():
    """知识库统计（第 34 节：gwyiki stats）"""
    stats_cmd.show_stats()


# ---------- Web UI（第 35-38 节 / Milestone 6） ----------

@app.command("web")
def web_cmd(
    host: str = typer.Option("127.0.0.1", "--host", help="监听地址"),
    port: int = typer.Option(8000, "--port", min=1, max=65535, help="端口"),
    reload: bool = typer.Option(False, "--reload", help="开发模式热重载"),
):
    """启动 Web UI（Dashboard / 知识 / 题目 / 错题 / 图谱 / 复习 / Inbox）"""
    import uvicorn

    from app.web.server import app as web_app

    console.print(f"[green]Web UI 已启动[/green] http://{host}:{port}")
    console.print("  Ctrl+C 停止")
    uvicorn.run(web_app, host=host, port=port, reload=reload)


# ---------- 分类树 ----------

taxonomy_app = typer.Typer(help="分类体系", no_args_is_help=True)
app.add_typer(taxonomy_app, name="taxonomy")


@taxonomy_app.command("list")
def taxonomy_list():
    """展示分类树（第 7-11 节）"""
    store = TaxonomyStore()
    table = Table(title="江苏省考分类体系")
    table.add_column("科目")
    table.add_column("分类路径")
    table.add_column("节点数", justify="right")
    for subject in store.subjects:
        nodes = [c for c in store.categories if c.subject == subject]
        table.add_row(subject, subject, str(len(nodes)))
    console.print(table)
    console.print("\n[dim]完整分类树见 taxonomy/*.yaml（顶层分类固定，AI 只能建议扩展，第 3.5 节）[/dim]")


@taxonomy_app.command("show")
def taxonomy_show(subject: str = typer.Argument(..., help="科目名：行测 / 申论 / 公基 / 江苏特色")):
    """展示科目分类树"""
    store = TaxonomyStore()
    if subject not in store.subjects:
        console.print(f"[red]科目不存在: {subject}[/red]（可用: {', '.join(store.subjects)}）")
        raise typer.Exit(code=1)
    console.print(f"[bold]{subject}[/bold]")
    for cat in store.categories:
        if cat.subject != subject or cat.level < 2:
            continue
        console.print("  " * (cat.level - 1) + f"- {cat.name}")


# ---------- 手动事件（测试用） ----------

event_app = typer.Typer(help="手动事件（调试用）", hidden=True)
app.add_typer(event_app, name="event")


@event_app.command("add")
def event_add(
    content: str = typer.Argument(..., help="内容"),
    source: EventSource = typer.Option(EventSource.MANUAL, "--source", help="来源"),
    event_type: EventType = typer.Option(EventType.MANUAL_IMPORT, "--type", help="事件类型"),
):
    """写入一条手动事件到 Inbox"""
    from app.collector.base import InboxStore
    from app.models.event import now_iso

    event = KnowledgeEvent(
        source=source,
        event_type=event_type,
        timestamp=now_iso(),
        content=content,
        status=EventStatus.PENDING,
    )
    path = InboxStore().write(event)
    console.print(f"[green]已写入[/green] {path.name}")
