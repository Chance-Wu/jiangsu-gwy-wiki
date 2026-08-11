"""Web UI（PROJECT_PLAN.md 第 35-38 节 / Milestone 6）。

FastAPI + Jinja2 + 原生 JS（零构建依赖，离线可用）。
本地个人工具，无鉴权（第 70 节：不做复杂用户系统）。
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import quote

import markdown as md
from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import __version__
from app.collector.base import InboxStore
from app.core.config import Settings, get_settings
from app.core.enums import KnowledgeStatus, MistakeType, ReviewResult
from app.learning.review import ReviewEngine
from app.learning.statistics import LearningStatistics
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository
from app.repository.mistake import MistakeRepository
from app.services.graph import GraphService
from app.services.knowledge import KnowledgeService
from app.services.mistake import MistakeService
from app.services.question import QuestionService
from app.services.sync import InboxService
from app.services.taxonomy import TaxonomyStore

WEB_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"

_WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")


class Services:
    """按 settings 懒加载的服务注册表（进程内单例，避免每请求重建）。"""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._cache: dict[str, object] = {}

    def _get(self, key: str, factory):
        if key not in self._cache:
            self._cache[key] = factory()
        return self._cache[key]

    @property
    def knowledge(self) -> KnowledgeService:
        return self._get("knowledge", lambda: KnowledgeService(self.settings))  # type: ignore[return-value]

    @property
    def question(self) -> QuestionService:
        return self._get("question", lambda: QuestionService(self.settings))  # type: ignore[return-value]

    @property
    def mistake(self) -> MistakeService:
        return self._get("mistake", lambda: MistakeService(self.settings))  # type: ignore[return-value]

    @property
    def review(self) -> ReviewEngine:
        return self._get("review", lambda: ReviewEngine(settings=self.settings))  # type: ignore[return-value]

    @property
    def graph(self) -> GraphService:
        return self._get("graph", lambda: GraphService(settings=self.settings))  # type: ignore[return-value]

    @property
    def inbox(self) -> InboxService:
        return self._get("inbox", lambda: InboxService(self.settings))  # type: ignore[return-value]

    @property
    def inbox_store(self) -> InboxStore:
        return self._get("inbox_store", lambda: InboxStore(self.settings))  # type: ignore[return-value]

    @property
    def statistics(self) -> LearningStatistics:
        return self._get("statistics", lambda: LearningStatistics(self.knowledge.markdown))  # type: ignore[return-value]

    @property
    def taxonomy(self) -> TaxonomyStore:
        return self._get("taxonomy", lambda: TaxonomyStore(self.settings))  # type: ignore[return-value]


def render_markdown(text: str) -> str:
    """Markdown → HTML；[[标题]] 转内部知识链接。"""
    if not text:
        return ""
    text = _WIKILINK.sub(
        lambda m: f"[{m.group(1).strip()}](/knowledge/{quote(m.group(1).strip())})", text
    )
    return md.markdown(text, extensions=["fenced_code", "tables", "sane_lists"])


def filter_knowledge(
    svc: Services,
    q: str = "",
    category: str = "",
    tag: str = "",
    difficulty: int | None = None,
    status: str = "",
    mastery_min: float | None = None,
) -> list[tuple[Knowledge, object]]:
    """第 37 节：搜索 / 分类 / 标签 / 难度 / 掌握度 / 状态过滤。"""
    knowledges = svc.knowledge.list()
    if q:
        q_lower = q.lower()
        knowledges = [
            k
            for k in knowledges
            if q_lower in k.title.lower()
            or q_lower in k.summary.lower()
            or q_lower in k.content.lower()
        ]
    if category:
        prefix = category.strip("/") + "/"
        knowledges = [k for k in knowledges if k.category_path.startswith(prefix)]
    if tag:
        knowledges = [k for k in knowledges if tag in k.tags]
    if difficulty is not None:
        knowledges = [k for k in knowledges if k.difficulty == difficulty]
    if status:
        knowledges = [k for k in knowledges if k.status.value == status]
    rows: list[tuple[Knowledge, object]] = []
    for k in knowledges:
        mastery = None
        if mastery_min is not None:
            mastery = svc.review.mastery.get(k)
            if mastery.score < mastery_min:
                continue
        rows.append((k, mastery))
    return rows


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="江苏省考 AI 知识库", version=__version__)
    app.state.services = Services(settings)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    templates.env.filters["md"] = render_markdown

    def svc(request: Request) -> Services:
        return request.app.state.services

    # ---------- Dashboard（第 36 节） ----------

    @app.get("/", response_class=HTMLResponse)
    def dashboard(request: Request):
        s = svc(request)
        stats = s.knowledge.stats()
        pending_count = len(s.inbox_store.pending())
        review_items = s.review.today(limit=5, include_all=True)
        recent_knowledge = sorted(s.knowledge.list(), key=lambda k: k.updated_at, reverse=True)[:5]
        recent_mistakes = sorted(s.mistake.list(), key=lambda m: m.created_at, reverse=True)[:5]
        weak = s.statistics.overview()
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "stats": stats,
                "pending_count": pending_count,
                "review_items": review_items,
                "recent_knowledge": recent_knowledge,
                "recent_mistakes": recent_mistakes,
                "weak": weak,
                "active": "dashboard",
            },
        )

    # ---------- Knowledge（第 37 节） ----------

    def _render_knowledge_table(request: Request, partial: bool):
        s = svc(request)
        q = request.query_params.get("q", "")
        category = request.query_params.get("category", "")
        tag = request.query_params.get("tag", "")
        difficulty = request.query_params.get("difficulty", "")
        status = request.query_params.get("status", "")
        mastery_min = request.query_params.get("mastery_min", "")
        sort = request.query_params.get("sort", "updated")
        limit = int(request.query_params.get("limit", "200"))

        rows = filter_knowledge(
            s,
            q=q,
            category=category,
            tag=tag,
            difficulty=int(difficulty) if difficulty else None,
            status=status,
            mastery_min=float(mastery_min) if mastery_min else None,
        )
        if sort == "mastery":
            rows.sort(key=lambda r: (r[1].score if r[1] else 0.0))
        else:
            rows.sort(key=lambda r: r[0].updated_at, reverse=True)
        rows = rows[:limit]
        template = "knowledge_table.html" if partial else "knowledge_list.html"
        return templates.TemplateResponse(
            request,
            template,
            {
                "rows": rows,
                "q": q,
                "category": category,
                "tag": tag,
                "difficulty": difficulty,
                "status": status,
                "mastery_min": mastery_min,
                "sort": sort,
                "categories": s.taxonomy.subjects,
                "active": "knowledge",
            },
        )

    @app.get("/knowledge", response_class=HTMLResponse)
    def knowledge_list(request: Request):
        return _render_knowledge_table(request, partial=False)

    @app.get("/knowledge/table", response_class=HTMLResponse)
    def knowledge_table(request: Request):
        return _render_knowledge_table(request, partial=True)

    @app.get("/knowledge/{ref}", response_class=HTMLResponse)
    def knowledge_detail(request: Request, ref: str):
        s = svc(request)
        try:
            knowledge = s.knowledge.get(ref)
        except Exception:
            return templates.TemplateResponse(
                request, "error.html", {"message": f"知识不存在: {ref}", "active": "knowledge"}, status_code=404
            )
        mastery = s.review.mastery.get(knowledge)
        all_knowledge = {k.id: k for k in s.knowledge.list()}
        by_title = {k.title: k for k in all_knowledge.values()}
        related: list[Knowledge] = []
        for r in [*knowledge.related, *(rel.target for rel in knowledge.relations)]:
            target = all_knowledge.get(r) or by_title.get(r)
            if target is not None and target.id != knowledge.id and target not in related:
                related.append(target)
        questions = [
            q
            for q in s.question.list()
            if knowledge.title in q.knowledge or knowledge.id in q.knowledge
        ]
        mistakes = [
            m
            for m in s.mistake.list()
            if m.knowledge_id in (knowledge.title, knowledge.id)
        ]
        history = s.review.review_records(knowledge.id, limit=10)
        return templates.TemplateResponse(
            request,
            "knowledge_detail.html",
            {
                "k": knowledge,
                "mastery": mastery,
                "related": related,
                "questions": questions,
                "mistakes": mistakes,
                "history": history,
                "quote": quote,
                "active": "knowledge",
            },
        )

    @app.post("/knowledge/{ref}/review")
    def knowledge_review(request: Request, ref: str, result: str = Form(...), confidence: float = Form(0.5)):
        s = svc(request)
        try:
            s.review.record(ref, ReviewResult(result), confidence=confidence)
        except Exception as exc:
            return templates.TemplateResponse(request, "error.html", {"message": str(exc), "active": ""}, status_code=400)
        return RedirectResponse(url=f"/knowledge/{quote(ref)}", status_code=303)

    # ---------- Question ----------

    @app.get("/questions", response_class=HTMLResponse)
    def questions(request: Request):
        s = svc(request)
        subject = request.query_params.get("subject", "")
        year = request.query_params.get("year", "")
        questions_list = s.question.list(
            subject=subject or None, year=int(year) if year else None
        )
        return templates.TemplateResponse(
            request,
            "questions.html",
            {"questions": questions_list, "subject": subject, "year": year, "active": "questions"},
        )

    @app.get("/questions/{qid}", response_class=HTMLResponse)
    def question_detail(request: Request, qid: str):
        s = svc(request)
        try:
            question = s.question.get(qid)
        except Exception:
            return templates.TemplateResponse(
                request, "error.html", {"message": f"题目不存在: {qid}", "active": "questions"}, status_code=404
            )
        return templates.TemplateResponse(
            request,
            "question_detail.html",
            {"q": question, "quote": quote, "active": "questions"},
        )

    # ---------- Mistake ----------

    @app.get("/mistakes", response_class=HTMLResponse)
    def mistakes(request: Request):
        s = svc(request)
        filter_value = None
        flag = request.query_params.get("resolved", "")
        if flag == "no":
            filter_value = False
        elif flag == "yes":
            filter_value = True
        mistakes_list = s.mistake.list(resolved=filter_value)
        return templates.TemplateResponse(
            request,
            "mistakes.html",
            {"mistakes": mistakes_list, "flag": flag, "active": "mistakes"},
        )

    @app.get("/mistakes/{mid}", response_class=HTMLResponse)
    def mistake_detail(request: Request, mid: str):
        s = svc(request)
        try:
            mistake = s.mistake.get(mid)
        except Exception:
            return templates.TemplateResponse(
                request, "error.html", {"message": f"错题不存在: {mid}", "active": "mistakes"}, status_code=404
            )
        return templates.TemplateResponse(
            request, "mistake_detail.html", {"m": mistake, "active": "mistakes"}
        )

    @app.post("/mistakes/{mid}/resolve")
    def mistake_resolve(request: Request, mid: str):
        s = svc(request)
        try:
            s.mistake.resolve(mid)
        except Exception:
            pass
        return RedirectResponse(url=f"/mistakes/{mid}", status_code=303)

    # ---------- Graph（第 38 节） ----------

    @app.get("/graph", response_class=HTMLResponse)
    def graph_page(request: Request):
        return templates.TemplateResponse(request, "graph.html", {"active": "graph"})

    @app.get("/api/graph")
    def graph_api(request: Request):
        s = svc(request)
        graph = s.graph.build()
        return {
            "nodes": [{"id": n, **attrs} for n, attrs in graph.nodes(data=True)],
            "edges": [
                {"source": u, "target": v, "type": attrs.get("type", "")}
                for u, v, attrs in graph.edges(data=True)
            ],
        }

    # ---------- Review（第 39 节） ----------

    @app.get("/review", response_class=HTMLResponse)
    def review_page(request: Request):
        s = svc(request)
        items = s.review.today(limit=50, include_all=True)
        mastery_rows = s.review.show_mastery()
        return templates.TemplateResponse(
            request,
            "review.html",
            {"items": items, "mastery_rows": mastery_rows, "quote": quote, "active": "review"},
        )

    # ---------- Inbox ----------

    @app.get("/inbox", response_class=HTMLResponse)
    def inbox(request: Request):
        s = svc(request)
        events = s.inbox.list()
        return templates.TemplateResponse(request, "inbox.html", {"events": events, "active": "inbox"})

    @app.post("/inbox/process")
    def inbox_process(request: Request):
        s = svc(request)
        report = s.inbox.process()
        return RedirectResponse(url=f"/inbox?processed={report.processed}&failed={report.failed}", status_code=303)

    # ---------- Search（第 31 节） ----------

    @app.get("/search", response_class=HTMLResponse)
    def search(request: Request, q: str = Query("", max_length=100), limit: int = Query(20, ge=1, le=100)):
        s = svc(request)
        results = s.knowledge.search(q, limit=limit) if q else []
        return templates.TemplateResponse(
            request,
            "search.html",
            {"q": q, "results": results, "active": "search"},
        )

    # ---------- Settings ----------

    @app.get("/settings", response_class=HTMLResponse)
    def settings(request: Request):
        s = svc(request)
        cfg = s.settings
        return templates.TemplateResponse(
            request,
            "settings.html",
            {
                "cfg": cfg,
                "stats": s.knowledge.stats(),
                "categories": len(s.taxonomy.categories),
                "active": "settings",
            },
        )

    return app


app = create_app()
