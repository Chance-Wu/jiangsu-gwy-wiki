"""gwyiki mistake —— 错题管理（PROJECT_PLAN.md 第 20 节）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.enums import MistakeType
from app.core.exceptions import GwyikiError
from app.services.mistake import MistakeService

app = typer.Typer(help="错题管理", no_args_is_help=True)

console = Console()


@app.command("add")
def add(
    question: str = typer.Option("", "--question", "-q", help="题目 id，例如 q2025-001"),
    knowledge: str = typer.Option("", "--knowledge", "-k", help="关联知识点（标题/slug）"),
    mtype: MistakeType = typer.Option(MistakeType.UNKNOWN, "--type", help="错误类型"),
    reason: str = typer.Option("", "--reason", help="为什么错"),
    correction: str = typer.Option("", "--correction", help="正确方法 / 如何避免"),
):
    """添加错题（自动反馈到知识点掌握度）"""
    try:
        mistake, knowledge_title = MistakeService().add(
            question_id=question,
            knowledge_ref=knowledge,
            mistake_type=mtype,
            reason=reason,
            correction=correction,
        )
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已记录错题[/green] {mistake.id}（{mistake.mistake_type.value}）")
    if knowledge_title:
        console.print(f"  掌握度已反馈: {knowledge_title}（错误次数 +1）")


@app.command("list")
def list_mistakes(
    unresolved: bool = typer.Option(False, "--unresolved", help="只看未解决"),
    resolved: bool = typer.Option(False, "--resolved", help="只看已解决"),
    limit: int = typer.Option(50, "--limit", help="最多显示条数"),
):
    """列出错题"""
    filter_value = None
    if unresolved:
        filter_value = False
    elif resolved:
        filter_value = True
    mistakes = MistakeService().list(resolved=filter_value)
    if not mistakes:
        console.print("[yellow]暂无错题[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"错题（{len(mistakes)}）")
    table.add_column("id")
    table.add_column("科目")
    table.add_column("类型")
    table.add_column("题目")
    table.add_column("知识点")
    table.add_column("状态")
    table.add_column("原因预览")
    for m in mistakes[:limit]:
        status = "已解决" if m.resolved else "未解决"
        table.add_row(
            m.id,
            m.subject,
            m.mistake_type.value,
            m.question_id or "-",
            m.knowledge_id or "-",
            status,
            m.reason.replace("\n", " ")[:24] or "-",
        )
    console.print(table)


@app.command("resolve")
def resolve_mistake(
    ref: str = typer.Argument(..., help="错题 id"),
    no_resolve: bool = typer.Option(False, "--no-resolve", help="标记为未解决"),
):
    """标记错题为已解决 / 未解决"""
    try:
        mistake = MistakeService().resolve(ref, resolved=not no_resolve)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已更新[/green] {mistake.id} -> {'已解决' if mistake.resolved else '未解决'}")


@app.command("show")
def show_mistake(ref: str = typer.Argument(..., help="错题 id")):
    """查看错题详情"""
    try:
        mistake = MistakeService().get(ref)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[bold]{mistake.id}[/bold] · {mistake.subject} · {mistake.mistake_type.value} · "
                  f"{'已解决' if mistake.resolved else '未解决'}")
    if mistake.question_id:
        console.print(f"题目: {mistake.question_id}")
    if mistake.knowledge_id:
        console.print(f"知识点: {mistake.knowledge_id}")
    console.print(f"\n[bold]错在哪里[/bold]\n{mistake.reason or '（未填写）'}")
    console.print(f"\n[bold]如何避免[/bold]\n{mistake.correction or '（未填写）'}")
