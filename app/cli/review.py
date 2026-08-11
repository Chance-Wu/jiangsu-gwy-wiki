"""gwyiki review —— 复习引擎（V1，PROJECT_PLAN.md Milestone 5，MVP 未实现）。"""

from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(help="复习与掌握度（V1）")

console = Console()


@app.command("today")
def today():
    console.print("[yellow]复习引擎属于 V1（Milestone 5），当前 MVP 未实现。[/yellow]")
    raise typer.Exit(code=2)
