"""gwyiki question —— 题库管理（PROJECT_PLAN.md 第 19 节）。"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from app.core.enums import QuestionType
from app.core.exceptions import GwyikiError
from app.services.question import QuestionService

app = typer.Typer(help="题库管理", no_args_is_help=True)

console = Console()


@app.command("add")
def add(
    content: str = typer.Argument(..., help="题干"),
    year: int = typer.Option(None, "--year", help="年份（默认今年）"),
    province: str = typer.Option("江苏", "--province", help="省份"),
    category: list[str] = typer.Option(None, "--category", "-c", help="分类路径（可多个），例如 -c 行测 资料分析"),
    subject: str = typer.Option("", "--subject", help="科目（缺省按分类推导）"),
    module: str = typer.Option("", "--module", help="模块（缺省按分类推导）"),
    qtype: QuestionType = typer.Option(QuestionType.SINGLE, "--type", help="题型"),
    difficulty: int = typer.Option(3, "--difficulty", min=1, max=5, help="难度 1-5"),
    answer: str = typer.Option("", "--answer", help="答案"),
    analysis: str = typer.Option("", "--analysis", help="解析"),
    source: str = typer.Option("", "--source", help="来源"),
    knowledge: list[str] = typer.Option(None, "--knowledge", "-k", help="关联知识点（标题/slug，可重复）"),
):
    """添加题目：questions/<科目>/<模块>/<年份>/NNN.md"""
    try:
        question = QuestionService().add(
            content=content,
            year=year,
            province=province,
            category=category or None,
            subject=subject,
            module=module,
            qtype=qtype,
            difficulty=difficulty,
            answer=answer,
            analysis=analysis,
            source=source,
            knowledge=knowledge or None,
        )
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]已添加[/green] {question.id}")
    console.print(f"  文件: questions/{question.file_path}")
    if question.knowledge:
        console.print(f"  关联知识: {', '.join(question.knowledge)}")


@app.command("list")
def list_questions(
    subject: str = typer.Option(None, "--subject", help="按科目过滤"),
    year: int = typer.Option(None, "--year", help="按年份过滤"),
    limit: int = typer.Option(50, "--limit", help="最多显示条数"),
):
    """列出题目"""
    questions = QuestionService().list(subject=subject, year=year)
    if not questions:
        console.print("[yellow]暂无题目[/yellow]")
        raise typer.Exit(code=0)
    table = Table(title=f"题目（{len(questions)}）")
    table.add_column("id")
    table.add_column("年份", justify="right")
    table.add_column("科目")
    table.add_column("模块")
    table.add_column("题型")
    table.add_column("难度", justify="right")
    table.add_column("题干预览")
    for q in questions[:limit]:
        preview = q.content.replace("\n", " ")[:30]
        table.add_row(q.id, str(q.year), q.subject, q.module or "-", q.question_type.value, str(q.difficulty), preview)
    console.print(table)


@app.command("show")
def show_question(
    ref: str = typer.Argument(..., help="题目 id，例如 q2025-001"),
    analysis: bool = typer.Option(False, "--analysis", help="同时显示答案与解析"),
):
    """查看题目详情"""
    try:
        question = QuestionService().get(ref)
    except GwyikiError as exc:
        console.print(f"[red]错误：{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[bold]{question.id}[/bold] · {question.year}年{question.province} · "
                  f"{question.subject}/{question.module or '-'} · 难度 {question.difficulty}/5")
    console.print(f"\n[bold]题干[/bold]\n{question.content}")
    if analysis:
        console.print(f"\n[bold]答案[/bold]\n{question.answer or '（未填写）'}")
        console.print(f"\n[bold]解析[/bold]\n{question.analysis or '（未填写）'}")
    if question.knowledge:
        console.print(f"\n[dim]关联知识: {', '.join(question.knowledge)}[/dim]")
