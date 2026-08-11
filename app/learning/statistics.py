"""学习统计（薄弱点分析，PROJECT_PLAN.md 第 73 节的基础版）。"""

from __future__ import annotations

from app.learning.mastery import MasteryService
from app.models.knowledge import Knowledge
from app.models.review import MasteryInfo
from app.repository.markdown import MarkdownRepository


class LearningStatistics:
    """基于掌握度与错题的学习统计。"""

    def __init__(self, markdown: MarkdownRepository | None = None) -> None:
        self.markdown = markdown or MarkdownRepository()
        self.mastery = MasteryService(self.markdown)

    def weak_points(self, limit: int = 10) -> list[tuple[Knowledge, MasteryInfo]]:
        """最薄弱的知识点：掌握度升序，错题数降序。"""
        rows = [(k, self.mastery.get(k)) for k in self.markdown.get_all()]
        rows.sort(key=lambda row: (row[1].score, -row[1].mistake_count))
        return rows[:limit]

    def overview(self) -> dict:
        """学习概览。"""
        rows = self.weak_points(limit=10**6)
        total = len(rows)
        if total == 0:
            return {"total": 0, "avg_score": 0.0, "weak": []}
        avg_score = sum(m.score for _, m in rows) / total
        mistake_count = sum(m.mistake_count for _, m in rows)
        reviewed = sum(1 for _, m in rows if m.review_count > 0)
        return {
            "total": total,
            "avg_score": round(avg_score, 2),
            "mistake_count": mistake_count,
            "reviewed": reviewed,
            "weak": [
                {"title": k.title, "score": m.score, "mistakes": m.mistake_count}
                for k, m in rows[:5]
            ],
        }
