"""gwyiki review / mastery —— 复习引擎与掌握度（PROJECT_PLAN.md 第 21/39/40 节）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.enums import ReviewResult
from app.core.exceptions import GwyikiError
from app.learning.review import ReviewEngine

app = typer.Typer(help="复习与掌握度", no_args_is_help=True)

console = Console()


def _engine() -> ReviewEngine:
    return ReviewEngine()


@app.command("today")
def today(
    limit: int = typer.Option(10, "--limit", min=1, max=50, help="最多显示条数"),
    all_items: bool = typer.Option(False, "--all", help="显示全部（不只到期）"),
):
    """今日复习列表（第 39 节：掌握度 × 错误 × 逾期 × 重要度）"""
    items = _engine().today(limit=limit, include_all=all_items)
    if not items:
        console.print("[green]今日无需复习 ✓[/green]")
        raise typer.Exit(code=0)
    table = Table(title=f"今日复习（{len(items)} 项）")
    table.add_column("评分", justify="right")
    table.add_column("标题", style="bold")
    table.add_column("分类")
    table.add_column("掌握度", justify="right")
    table.add_column("错题", justify="right")
    table.add_column("状态")
    for item in items:
        due = f"逾期 {item.due_days} 天" if item.due_days > 0 else ("今日到期" if item.due_days == 0 else f"{abs(item.due_days)} 天后")
        table.add_row(
            f"{item.score:.2f}",
            item.title,
            item.category or "-",
            f"{item.mastery.score:.2f}",
            str(item.mastery.mistake_count),
            due,
        )
    console.print(table)
    if items and items[0].reasons:
        console.print(f"[dim]最高分构成: {', '.join(items[0].reasons)}[/dim]")


@app.command("record")
def record(
    ref: str = typer.Argument(..., help="知识点（slug/标题）"),
    result: ReviewResult = typer.Option(ReviewResult.CORRECT, "--result", help="复习结果"),
    confidence: float = typer.Option(0.5, "--confidence", min=0.0, max=1.0, help="自我评估置信度"),
    duration: int = typer.Option(0, "--duration", min=0, help="复习耗时（秒）"),
):
    """记录一次复习：更新掌握度并写入复习历史"""
    try:
        mastery = _engine().record(ref, result, confidence=confidence, duration=duration)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(
        f"[green]已记录[/green] {ref} -> {result.value} | "
        f"掌握度 {mastery.score:.2f}（复习 {mastery.review_count} 次 / 正确 {mastery.correct_count} / 错误 {mastery.mistake_count}）"
    )


@app.command("mastery")
def mastery_show(
    ref: str = typer.Argument(None, help="知识点（缺省显示全部）"),
    limit: int = typer.Option(30, "--limit", help="最多显示条数"),
):
    """查看掌握度（第 21 节）"""
    rows = _engine().show_mastery(ref)
    if not rows:
        console.print("[yellow]暂无知识点[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"掌握度（{len(rows)}）")
    table.add_column("标题", style="bold")
    table.add_column("分类")
    table.add_column("掌握度", justify="right")
    table.add_column("置信度", justify="right")
    table.add_column("复习", justify="right")
    table.add_column("正确", justify="right")
    table.add_column("错误", justify="right")
    table.add_column("上次复习")
    for knowledge, mastery in rows[:limit]:
        table.add_row(
            knowledge.title,
            knowledge.category_path or "-",
            f"{mastery.score:.2f}",
            f"{mastery.confidence:.2f}",
            str(mastery.review_count),
            str(mastery.correct_count),
            str(mastery.mistake_count),
            mastery.last_review or "从未",
        )
    console.print(table)


@app.command("history")
def review_history(
    ref: str = typer.Argument(None, help="知识点（缺省显示全部）"),
    limit: int = typer.Option(20, "--limit", help="最多显示条数"),
):
    """查看复习历史（review_record，第 54 节）"""
    records = _engine().review_records(ref, limit=limit)
    if not records:
        console.print("[yellow]暂无复习记录[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"复习历史（{len(records)} 条）")
    table.add_column("日期")
    table.add_column("知识点")
    table.add_column("结果")
    table.add_column("置信度", justify="right")
    table.add_column("耗时(秒)", justify="right")
    for r in records:
        table.add_row(r.review_date, r.knowledge_id, r.result.value, f"{r.confidence:.2f}", str(r.duration))
    console.print(table)
