"""错题服务（PROJECT_PLAN.md 第 20/46 节）。

错题以 Markdown 落盘（mistakes/），创建时：
1) 写入 mistake_created 事件（第 55 节）
2) 关联知识点掌握度反馈（mistake_count +1，拉低掌握度，第 21 节）
"""

from __future__ import annotations

import logging

from app.collector.base import InboxStore
from app.core.config import Settings, get_settings
from app.core.enums import EventSource, EventType, MistakeType
from app.core.exceptions import GwyikiValidationError, KnowledgeNotFoundError
from app.learning.mastery import MasteryService
from app.models.event import KnowledgeEvent, now_iso
from app.models.mistake import Mistake
from app.repository.markdown import MarkdownRepository
from app.repository.mistake import MistakeRepository
from app.repository.sqlite import SqliteRepository

logger = logging.getLogger("gwyiki.service")


class MistakeService:
    """错题入口。"""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.repo = MistakeRepository(self.settings)
        self.markdown = MarkdownRepository(self.settings)
        self.sqlite = SqliteRepository(self.settings)
        self.mastery = MasteryService(self.markdown)

    # ---------- 创建 ----------

    def add(
        self,
        question_id: str = "",
        knowledge_ref: str = "",
        mistake_type: MistakeType = MistakeType.UNKNOWN,
        reason: str = "",
        correction: str = "",
        rebuild_index: bool = True,
    ) -> tuple[Mistake, str | None]:
        """添加错题：mistakes/<科目>/<id>.md；返回 (错题, 受影响的知识标题或 None)。"""
        if not reason.strip() and not question_id:
            raise GwyikiValidationError("请提供题目（--question）或错误原因（--reason）")

        subject = "未分类"
        knowledge_title: str | None = None
        if knowledge_ref:
            try:
                knowledge = self.markdown.require(knowledge_ref)
                subject = knowledge.category[0] if knowledge.category else subject
                knowledge_title = knowledge.title
                # 掌握度反馈：错误次数 +1
                mastery = self.mastery.on_mistake(knowledge)
                self.mastery.save(knowledge, mastery)
                logger.info("mastery updated after mistake: %s -> %.2f", knowledge.id, mastery.score)
            except KnowledgeNotFoundError:
                logger.warning("错题关联的知识不存在，忽略: %s", knowledge_ref)
        elif question_id:
            try:
                question = self._find_question(question_id)
                if question:
                    subject = question.subject or subject
            except KnowledgeNotFoundError:
                logger.warning("错题关联的题目不存在，忽略: %s", question_id)

        mistake = Mistake(
            id=self.repo.next_id(),
            question_id=question_id,
            knowledge_id=knowledge_title or knowledge_ref,
            mistake_type=mistake_type,
            reason=reason,
            correction=correction,
            subject=subject,
        )
        path = self.repo.write(mistake)
        mistake.file_path = self.repo.relative(path)

        InboxStore(self.settings).write(
            KnowledgeEvent(
                source=EventSource.CLI,
                event_type=EventType.MISTAKE_CREATED,
                timestamp=now_iso(),
                content=reason,
                metadata={
                    "mistake_id": mistake.id,
                    "question_id": mistake.question_id,
                    "knowledge_id": mistake.knowledge_id,
                },
            )
        )

        if rebuild_index:
            self._rebuild()
        return mistake, knowledge_title

    def _find_question(self, question_id: str):
        from app.repository.question import QuestionRepository

        return QuestionRepository(self.settings).get(question_id)

    # ---------- 查询 / 更新 ----------

    def get(self, ref: str) -> Mistake:
        return self.repo.require(ref)

    def list(self, resolved: bool | None = None) -> list[Mistake]:
        if resolved is not None:
            return [m for m in self.repo.get_all() if m.resolved is resolved]
        return self.repo.get_all()

    def resolve(self, ref: str, resolved: bool = True, rebuild_index: bool = True) -> Mistake:
        """标记错题为已解决/未解决（第 20 节 resolved 字段）。"""
        mistake = self.repo.require(ref)
        if mistake.resolved != resolved:
            mistake.resolved = resolved
            self.repo.write(mistake)
            if rebuild_index:
                self._rebuild()
        return self.repo.require(ref)

    def stats(self) -> dict:
        stats = self.sqlite.stats()
        return {
            "total": stats["mistakes"],
            "unresolved": stats["unresolved_mistakes"],
        }

    # ---------- 重建 ----------

    def _rebuild(self) -> None:
        from app.services.knowledge import KnowledgeService

        KnowledgeService(self.settings).rebuild()
