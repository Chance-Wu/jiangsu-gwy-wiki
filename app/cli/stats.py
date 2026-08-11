"""gwyiki stats —— 统计（第 36 节 Dashboard 的 CLI 版）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.exceptions import GwyikiError
from app.services.knowledge import KnowledgeService

app = typer.Typer(help="知识库统计")

console = Console()


@app.command("show")
def show_stats():
    """展示知识库统计信息"""
    try:
        stats = KnowledgeService().stats()
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)

    table = Table(title="知识库统计")
    table.add_column("指标")
    table.add_column("值", justify="right")
    table.add_row("知识点总数", str(stats["knowledge_total"]))
    table.add_row("题目数", str(stats["questions"]))
    table.add_row("错题数", str(stats["mistakes"]))
    table.add_row("未解决错题", str(stats["unresolved_mistakes"]))
    table.add_row("复习记录", str(stats["review_records"]))
    table.add_row("知识关系数", str(stats["relations"]))
    table.add_row("分类节点数", str(stats["categories"]))
    table.add_row("标签数", str(stats["tags"]))
    table.add_row("待处理 Inbox 事件", str(stats["events_pending"]))
    table.add_row("校验错误", str(stats["validate_errors"]))
    table.add_row("校验警告", str(stats["validate_warnings"]))
    table.add_row("FTS5 全文搜索", "可用" if stats["fts_available"] else "不可用（LIKE 回退）")
    table.add_row("LLM", stats["llm"])
    console.print(table)

    if stats.get("knowledge_by_subject"):
        sub_table = Table(title="按科目分布")
        sub_table.add_column("科目")
        sub_table.add_column("数量", justify="right")
        for subject, count in sorted(stats["knowledge_by_subject"].items()):
            sub_table.add_row(subject, str(count))
        console.print(sub_table)

    if stats.get("knowledge_by_status"):
        status_table = Table(title="按状态分布")
        status_table.add_column("状态")
        status_table.add_column("数量", justify="right")
        for status, count in sorted(stats["knowledge_by_status"].items()):
            status_table.add_row(status, str(count))
        console.print(status_table)
