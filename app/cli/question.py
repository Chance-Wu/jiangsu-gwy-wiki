"""gwyiki question —— 题库（V1，PROJECT_PLAN.md Milestone 5，MVP 未实现）。"""

from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(help="题库管理（V1）")

console = Console()


@app.command("add")
def add(_: str = typer.Argument("", help="题目标识")):
    console.print("[yellow]题库功能属于 V1（Milestone 5），当前 MVP 未实现。[/yellow]")
    raise typer.Exit(code=2)
