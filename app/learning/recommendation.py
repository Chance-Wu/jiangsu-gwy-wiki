"""复习推荐（PROJECT_PLAN.md 第 39/40 节）。

第一阶段规则算法：

    review_score = importance × weakness × overdue × mistake_factor
"""

from __future__ import annotations

from datetime import date

from app.core.enums import KnowledgeStatus
from app.models.knowledge import Knowledge
from app.models.review import MasteryInfo

# 复习间隔（天），按复习次数递增：第 1 次复习后 1 天，之后 2/4/8/16/30/60
INTERVALS = (1, 2, 4, 8, 16, 30, 60)


def interval_days(mastery: MasteryInfo) -> int:
    """根据复习次数给出建议间隔（天）。"""
    idx = min(mastery.review_count, len(INTERVALS) - 1)
    return INTERVALS[idx]


def days_since(last_review: str, today: date | None = None) -> int | None:
    """距上次复习的天数；从未复习返回 None。"""
    if not last_review:
        return None
    today = today or date.today()
    try:
        last = date.fromisoformat(last_review)
    except ValueError:
        return None
    return (today - last).days


def overdue_days(mastery: MasteryInfo, today: date | None = None) -> int:
    """已逾期天数：未到期为 <=0 的负数/零。"""
    elapsed = days_since(mastery.last_review, today)
    if elapsed is None:
        return 0  # 从未复习 → 视为待首次复习（due=0，由 overdue_factor=1.0 覆盖）
    return elapsed - interval_days(mastery)


def overdue_factor(mastery: MasteryInfo, today: date | None = None) -> float:
    """逾期因子：从未复习 = 1.0；到期后随逾期天数线性增长（上限 1.5）。"""
    elapsed = days_since(mastery.last_review, today)
    if elapsed is None:
        return 1.0
    return min(1.5, max(0.0, elapsed / max(interval_days(mastery), 1)))


def review_score(knowledge: Knowledge, mastery: MasteryInfo, today: date | None = None) -> tuple[float, list[str]]:
    """计算复习评分（第 40 节）与评分构成。"""
    importance = knowledge.importance / 5.0
    weakness = 1.0 - mastery.score
    overdue = overdue_factor(mastery, today)
    mistake_factor = 1.0 + min(mastery.mistake_count, 4) * 0.4

    reasons: list[str] = []
    if knowledge.importance >= 4:
        reasons.append(f"重要度 {knowledge.importance}/5")
    if weakness > 0.3:
        reasons.append(f"掌握度低 ({mastery.score:.2f})")
    if overdue >= 1.0:
        reasons.append("已到期/逾期")
    if mastery.mistake_count > 0:
        reasons.append(f"错 {mastery.mistake_count} 次")

    score = importance * weakness * overdue * mistake_factor
    return round(score, 3), reasons


def is_reviewable(knowledge: Knowledge) -> bool:
    """只对正式知识做复习推荐（candidate 待审、deprecated 排除）。"""
    return knowledge.status in (KnowledgeStatus.PUBLISHED, KnowledgeStatus.VERIFIED, KnowledgeStatus.REVIEWING)
