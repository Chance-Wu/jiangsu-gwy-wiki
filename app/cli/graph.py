"""gwyiki graph —— 知识图谱（第 18/34/38 节）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.enums import RelationType
from app.core.exceptions import GwyikiError
from app.services.graph import GraphService

app = typer.Typer(help="知识图谱", no_args_is_help=True)

console = Console()


@app.command("build")
def build():
    """构建并导出图谱（graph/knowledge.json + graph/knowledge.graphml，验收 E）"""
    try:
        graph = GraphService().build()
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(
        f"[green]图谱已导出[/green] {graph.number_of_nodes()} 节点 / {graph.number_of_edges()} 边"
    )
    console.print("  -> graph/knowledge.json")
    console.print("  -> graph/knowledge.graphml")


@app.command("show")
def show(
    ref: str = typer.Argument(..., help="知识 slug / 标题，或 cat:分类路径"),
    depth: int = typer.Option(2, "--depth", min=1, max=5, help="展开深度"),
):
    """查看某个知识点的图谱局部视图（第 38 节）"""
    try:
        view = GraphService().show(ref, depth=depth)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[bold]{view['center']}[/bold] 的 {view['depth']} 跳局部图谱")
    table = Table(title="关联")
    table.add_column("知识")
    table.add_column("方向")
    table.add_column("关系")
    for n in view["neighbors"]:
        table.add_row(n["id"], n["direction"], n.get("type", ""))
    console.print(table)


@app.command("stats")
def graph_stats():
    """图谱统计"""
    try:
        stats = GraphService().stats()
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"节点: {stats['nodes']}  边: {stats['edges']}  孤立知识: {stats['isolated']}")
