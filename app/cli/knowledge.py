"""gwyiki knowledge —— 知识点管理（第 34 节 / 第 76 节验收 A-D）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.enums import KnowledgeStatus, KnowledgeType, RelationType
from app.core.exceptions import DuplicateKnowledgeError, GwyikiError
from app.services.knowledge import KnowledgeService

app = typer.Typer(help="知识点管理", no_args_is_help=True)

console = Console()


def _service() -> KnowledgeService:
    return KnowledgeService()


@app.command("add")
def add(
    title: str = typer.Argument(..., help="知识标题，例如 增长率"),
    category: list[str] = typer.Option(None, "--category", "-c", help="分类路径（可多个参数），例如 -c 行测 资料分析 增长"),
    summary: str = typer.Option("", "--summary", "-s", help="摘要"),
    content: str = typer.Option(None, "--content", help="正文内容"),
    content_file: str = typer.Option(None, "--content-file", help="从文件读取正文"),
    ktype: KnowledgeType = typer.Option(KnowledgeType.CONCEPT, "--type", help="知识类型"),
    difficulty: int = typer.Option(2, "--difficulty", min=1, max=5, help="难度 1-5"),
    importance: int = typer.Option(3, "--importance", min=1, max=5, help="重要度 1-5"),
    tag: list[str] = typer.Option(None, "--tag", help="标签（可重复）"),
    source: str = typer.Option("", "--source", help="来源"),
    status: KnowledgeStatus = typer.Option(KnowledgeStatus.PUBLISHED, "--status", help="初始状态"),
    force: bool = typer.Option(False, "--force", help="重复时强制创建"),
    no_classify: bool = typer.Option(False, "--no-classify", help="不自动分类"),
):
    """创建知识点（自动查重与分类）"""
    try:
        if content_file:
            from pathlib import Path

            content = Path(content_file).read_text(encoding="utf-8")
        knowledge = _service().add(
            title=title,
            category=category or None,
            summary=summary,
            content=content,
            ktype=ktype,
            difficulty=difficulty,
            importance=importance,
            tags=tag or None,
            source=source,
            status=status,
            auto_classify=not no_classify,
            allow_duplicate=force,
        )
    except DuplicateKnowledgeError as exc:
        console.print(f"[yellow]重复：{exc}[/yellow]")
        raise typer.Exit(code=2)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已创建[/green] {knowledge.title}")
    console.print(f"  分类: {'/'.join(knowledge.category) or '(未分类)'}")
    console.print(f"  id: {knowledge.id}")
    console.print(f"  文件: knowledge/{knowledge.file_path}")


@app.command("show")
def show(
    ref: str = typer.Argument(..., help="slug / 标题 / 相对路径"),
    content: bool = typer.Option(False, "--content", help="同时显示正文"),
):
    """查看知识点详情"""
    try:
        knowledge = _service().get(ref)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    table = Table(title=f"知识：{knowledge.title}", show_header=False, title_justify="left")
    table.add_column("字段", style="cyan", no_wrap=True)
    table.add_column("值")
    for label, value in [
        ("id", knowledge.id),
        ("分类", "/".join(knowledge.category) or "-"),
        ("类型", knowledge.type.value),
        ("状态", knowledge.status.value),
        ("难度", str(knowledge.difficulty)),
        ("重要度", str(knowledge.importance)),
        ("置信度", f"{knowledge.confidence:.2f}"),
        ("已核实", "是" if knowledge.verified else "否"),
        ("标签", ", ".join(knowledge.tags) or "-"),
        ("来源", knowledge.source or "-"),
        ("摘要", knowledge.summary or "-"),
        ("关联", ", ".join(knowledge.related) or "-"),
        ("文件", knowledge.file_path),
    ]:
        table.add_row(label, value)
    if knowledge.relations:
        rel_lines = [f"{r.target} ({r.type.value}, {r.confidence:.1f})" for r in knowledge.relations]
        table.add_row("显式关系", "\n".join(rel_lines))
    console.print(table)
    if content:
        console.print("\n[bold]正文[/bold]")
        console.print(knowledge.content)


@app.command("list")
def list_knowledge(
    status: KnowledgeStatus | None = typer.Option(None, "--status", help="按状态过滤"),
    category: str = typer.Option(None, "--category", help="按分类路径前缀过滤，例如 行测/资料分析"),
    limit: int = typer.Option(100, "--limit", help="最多显示条数"),
):
    """列出知识点"""
    knowledges = _service().list(status)
    if category:
        prefix = category.strip("/") + "/"
        knowledges = [k for k in knowledges if k.category_path.startswith(prefix)]
    table = Table(title=f"知识点（{len(knowledges)}）")
    table.add_column("标题", style="bold")
    table.add_column("分类")
    table.add_column("类型")
    table.add_column("状态")
    table.add_column("重要度", justify="right")
    for k in knowledges[:limit]:
        table.add_row(k.title, k.category_path or "-", k.type.value, k.status.value, str(k.importance))
    console.print(table)


@app.command("update")
def update(
    ref: str = typer.Argument(..., help="slug / 标题"),
    title: str = typer.Option(None, "--title", help="新标题"),
    status: KnowledgeStatus = typer.Option(None, "--status", help="新状态"),
    summary: str = typer.Option(None, "--summary", help="新摘要"),
    category: list[str] = typer.Option(None, "--category", help="新分类路径"),
    importance: int = typer.Option(None, "--importance", min=1, max=5, help="重要度 1-5"),
    ktype: KnowledgeType = typer.Option(None, "--type", help="知识类型"),
    verified: bool = typer.Option(None, "--verified/--no-verified", help="是否已核实"),
    content_file: str = typer.Option(None, "--content-file", help="从文件写入正文"),
    tag: list[str] = typer.Option(None, "--tag", help="标签（可重复，覆盖原标签）"),
):
    """更新知识点字段"""
    fields = {
        k: v
        for k, v in {
            "title": title,
            "status": status,
            "summary": summary,
            "category": category,
            "importance": importance,
            "type": ktype,
            "verified": verified,
            "tags": tag,
        }.items()
        if v is not None
    }
    if content_file:
        from pathlib import Path

        fields["content"] = Path(content_file).read_text(encoding="utf-8")
    try:
        knowledge = _service().update(ref, **fields)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已更新[/green] {knowledge.title} ({knowledge.status.value})")


@app.command("status")
def status_counts():
    """按状态统计知识点"""
    knowledges = _service().list()
    counts: dict[str, int] = {}
    for k in knowledges:
        counts[k.status.value] = counts.get(k.status.value, 0) + 1
    table = Table(title=f"状态统计（共 {len(knowledges)}）")
    table.add_column("状态")
    table.add_column("数量", justify="right")
    for status, count in sorted(counts.items()):
        table.add_row(status, str(count))
    console.print(table)


@app.command("merge")
def merge(
    target: str = typer.Argument(..., help="保留的目标知识"),
    source: str = typer.Argument(..., help="被合并的知识（合并后标记 deprecated）"),
    yes: bool = typer.Option(False, "--yes", help="跳过确认"),
):
    """合并两个知识点：A B → A，B 标记 deprecated（第 30 节）"""
    if not yes:
        confirm = typer.confirm(f"确认把「{source}」合并进「{target}」？（{source} 将标记为 deprecated）", default=False)
        if not confirm:
            console.print("已取消")
            raise typer.Exit(code=0)
    try:
        knowledge = _service().merge(target, source)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]合并完成[/green] -> {knowledge.title}（{knowledge.status.value}）")


@app.command("delete")
def delete(
    ref: str = typer.Argument(..., help="slug / 标题"),
    yes: bool = typer.Option(False, "--yes", help="跳过确认"),
):
    """删除知识点（危险操作，需确认，第 63 节）"""
    if not yes:
        confirm = typer.confirm(f"确认删除「{ref}」？（不可恢复，建议先提交 Git）", default=False)
        if not confirm:
            console.print("已取消")
            raise typer.Exit(code=0)
    deleted = _service().delete(ref)
    if deleted:
        console.print(f"[green]已删除[/green] {ref}")
    else:
        console.print(f"[yellow]未找到[/yellow] {ref}")
        raise typer.Exit(code=2)
