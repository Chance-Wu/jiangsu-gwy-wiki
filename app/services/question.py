"""题目服务（PROJECT_PLAN.md 第 19/55 节）。

题目以 Markdown 落盘（questions/），SQLite 仅做索引；创建时写 question_created 事件。
"""

from __future__ import annotations

import logging
from datetime import date

from app.collector.base import InboxStore
from app.core.config import Settings, get_settings
from app.core.enums import EventSource, EventType, QuestionType
from app.core.exceptions import GwyikiValidationError, TaxonomyError
from app.models.event import KnowledgeEvent, now_iso
from app.models.question import Question
from app.repository.question import QuestionRepository
from app.repository.sqlite import SqliteRepository
from app.services.taxonomy import TaxonomyStore

logger = logging.getLogger("gwyiki.service")


class QuestionService:
    """题库入口。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.repo = QuestionRepository(self.settings)
        self.sqlite = SqliteRepository(self.settings)
        self.taxonomy = TaxonomyStore(self.settings)

    # ---------- 创建 ----------

    def add(
        self,
        content: str,
        year: int | None = None,
        province: str = "江苏",
        category: list[str] | None = None,
        subject: str = "",
        module: str = "",
        qtype: QuestionType = QuestionType.SINGLE,
        difficulty: int = 3,
        answer: str = "",
        analysis: str = "",
        source: str = "",
        knowledge: list[str] | None = None,
        rebuild_index: bool = True,
    ) -> Question:
        """添加题目：questions/<科目>/<模块>/<年份>/NNN.md。"""
        content = content.strip()
        if not content:
            raise GwyikiValidationError("题干不能为空")

        category_path: list[str] = []
        if category:
            resolved = self.taxonomy.resolve(category)
            if resolved is None:
                raise TaxonomyError(f"分类不存在: {'/'.join(category)}")
            category_path = list(resolved.path)
            subject = subject or category_path[0]
            module = module or (category_path[1] if len(category_path) > 1 else "")

        question = Question(
            id=self.repo.next_id(year),
            year=year or date.today().year,
            province=province,
            subject=subject or "行测",
            module=module,
            category=category_path,
            question_type=qtype,
            difficulty=difficulty,
            content=content,
            answer=answer,
            analysis=analysis,
            source=source,
            knowledge=knowledge or [],
        )
        path = self.repo.write(question)
        question.file_path = self.repo.relative(path)

        # 第 55 节：question_created 事件
        InboxStore(self.settings).write(
            KnowledgeEvent(
                source=EventSource.CLI,
                event_type=EventType.QUESTION_CREATED,
                timestamp=now_iso(),
                content="",
                metadata={"question_id": question.id, "subject": question.subject},
            )
        )

        if rebuild_index:
            self._rebuild()
        return question

    # ---------- 查询 ----------

    def get(self, ref: str) -> Question:
        return self.repo.require(ref)

    def list(self, subject: str | None = None, year: int | None = None) -> list[Question]:
        if subject or year:
            return self.sqlite.list_questions(subject=subject, year=year)
        return self.repo.get_all()

    def stats(self) -> dict:
        stats = self.sqlite.stats()
        return {"total": stats["questions"], "by_subject": {}}

    # ---------- 重建 ----------

    def _rebuild(self) -> None:
        # 复用 KnowledgeService 的全量重建，避免两套索引逻辑
        from app.services.knowledge import KnowledgeService

        KnowledgeService(self.settings).rebuild()
