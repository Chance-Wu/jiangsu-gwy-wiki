"""掌握度计算（PROJECT_PLAN.md 第 21 节）。

掌握度不是永久值：随做题、错误、复习、再次正确动态变化。
持久化在知识 frontmatter 的 mastery 块中（Source of Truth，重建不丢失）。
"""

from __future__ import annotations

from app.models.knowledge import Knowledge
from app.models.review import MasteryInfo
from app.repository.markdown import MarkdownRepository


class MasteryService:
    """读取 / 更新 / 重算单个知识的掌握度。"""

    def __init__(self, markdown: MarkdownRepository) -> None:
        self.markdown = markdown

    # ---------- 读取 ----------

    def get(self, knowledge: Knowledge) -> MasteryInfo:
        """从知识 frontmatter 读取掌握度；无记录时返回初始值。"""
        if knowledge.mastery is not None:
            return knowledge.mastery
        return MasteryInfo()

    # ---------- 重算（第 21 节公式） ----------

    def compute(self, mastery: MasteryInfo) -> MasteryInfo:
        """根据正确/错误/复习次数重算 score 与 confidence。

        score = 0.3 + 0.7 × (0.65 × 正确率 + 0.35 × 复习进度)
        - 正确率 = correct_count / (correct_count + mistake_count)
        - 复习进度 = min(review_count / 5, 1)
        从未作答的知识保持 0.3（低掌握度，优先复习）。
        """
        if mastery.review_count == 0 and mastery.mistake_count == 0:
            mastery.score = 0.3
            mastery.confidence = 0.4
            return mastery
        total = mastery.correct_count + mastery.mistake_count
        correct_ratio = mastery.correct_count / max(total, 1)
        review_progress = min(mastery.review_count / 5.0, 1.0)
        mastery.score = round(0.3 + 0.7 * (0.65 * correct_ratio + 0.35 * review_progress), 2)
        mastery.confidence = round(min(1.0, 0.4 + 0.3 * correct_ratio + 0.1 * mastery.review_count), 2)
        return mastery

    # ---------- 写入 ----------

    def save(self, knowledge: Knowledge, mastery: MasteryInfo) -> Knowledge:
        """把掌握度写回知识 frontmatter（保留正文）。"""
        knowledge.mastery = mastery
        self.markdown.write(knowledge)
        return knowledge

    # ---------- 事件驱动更新 ----------

    def on_review(self, knowledge: Knowledge, correct: bool) -> MasteryInfo:
        """一次复习后更新（第 21 节：做题/复习 → 正确/错误 → 掌握度变化）。"""
        mastery = self.get(knowledge)
        mastery.review_count += 1
        if correct:
            mastery.correct_count += 1
        else:
            mastery.mistake_count += 1
        from datetime import date

        mastery.last_review = date.today().isoformat()
        return self.compute(mastery)

    def on_mistake(self, knowledge: Knowledge) -> MasteryInfo:
        """新增错题后更新（错误会拉低掌握度）。"""
        mastery = self.get(knowledge)
        mastery.mistake_count += 1
        return self.compute(mastery)
