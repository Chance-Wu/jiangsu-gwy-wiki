"""复习引擎（PROJECT_PLAN.md 第 39 节）。

每天根据掌握度 / 错误次数 / 最后复习时间 / 重要度 / 难度 计算今日复习列表。
"""

from __future__ import annotations

import logging
from datetime import date, datetime

from app.core.config import Settings, get_settings
from app.core.enums import ReviewResult
from app.core.exceptions import GwyikiValidationError, KnowledgeNotFoundError
from app.learning.mastery import MasteryService
from app.learning.recommendation import (
    is_reviewable,
    overdue_days,
    review_score,
)
from app.models.knowledge import Knowledge
from app.models.review import MasteryInfo, ReviewItem, ReviewRecord
from app.repository.markdown import MarkdownRepository
from app.repository.sqlite import SqliteRepository

logger = logging.getLogger("gwyiki.review")


class ReviewEngine:
    """今日复习列表生成与复习结果记录。"""

    def __init__(
        self,
        markdown: MarkdownRepository | None = None,
        sqlite: SqliteRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.markdown = markdown or MarkdownRepository(self.settings)
        self.sqlite = sqlite or SqliteRepository(self.settings)
        self.mastery = MasteryService(self.markdown)

    # ---------- 今日复习列表（第 39 节） ----------

    def today(self, limit: int = 10, include_all: bool = False) -> list[ReviewItem]:
        """按 review_score 降序返回今日复习列表。

        include_all=False 时只返回「到期/接近到期」的知识（score >= 0.1）。
        """
        items: list[ReviewItem] = []
        today = date.today()
        for knowledge in self.markdown.get_all():
            if not is_reviewable(knowledge):
                continue
            mastery = self.mastery.get(knowledge)
            score, reasons = review_score(knowledge, mastery, today)
            if not include_all and score < 0.1:
                continue
            items.append(
                ReviewItem(
                    knowledge_id=knowledge.id,
                    title=knowledge.title,
                    category=knowledge.category_path,
                    importance=knowledge.importance,
                    mastery=mastery,
                    score=score,
                    due_days=overdue_days(mastery, today),
                    reasons=reasons,
                )
            )
        items.sort(key=lambda item: item.score, reverse=True)
        return items[:limit]

    # ---------- 记录复习（第 21/54 节） ----------

    def record(
        self,
        ref: str,
        result: ReviewResult,
        confidence: float = 0.5,
        duration: int = 0,
    ) -> MasteryInfo:
        """记录一次复习：更新掌握度（frontmatter）+ 写入 review_record（历史）。"""
        knowledge = self.markdown.require(ref)
        mastery = self.mastery.on_review(knowledge, correct=(result == ReviewResult.CORRECT))
        self.mastery.save(knowledge, mastery)

        self.sqlite.insert_review_record(
            ReviewRecord(
                knowledge_id=knowledge.id,
                review_date=date.today().isoformat(),
                result=result,
                confidence=confidence,
                duration=duration,
                created_at=datetime.now().isoformat(timespec="seconds"),
            )
        )
        logger.info("review recorded: %s -> %s (%s)", knowledge.id, result.value, mastery.score)
        return mastery

    def show_mastery(self, ref: str | None = None) -> list[tuple[Knowledge, MasteryInfo]]:
        """查看一个（或全部）知识的掌握度。"""
        if ref is not None:
            knowledge = self.markdown.require(ref)
            return [(knowledge, self.mastery.get(knowledge))]
        return [(k, self.mastery.get(k)) for k in self.markdown.get_all()]

    def review_records(self, ref: str | None = None, limit: int = 50) -> list[ReviewRecord]:
        knowledge_id = None
        if ref is not None:
            knowledge_id = self.markdown.require(ref).id
        return self.sqlite.list_review_records(knowledge_id=knowledge_id, limit=limit)
