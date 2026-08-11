"""掌握度与复习推荐测试（第 21/40 节）。"""

from __future__ import annotations

from datetime import date, timedelta

from app.core.enums import KnowledgeStatus
from app.learning.mastery import MasteryService
from app.learning.recommendation import interval_days, is_reviewable, overdue_days, review_score
from app.models.knowledge import Knowledge
from app.models.review import MasteryInfo
from app.repository.markdown import MarkdownRepository


def test_new_knowledge_default_low_mastery(settings):
    service = MasteryService(MarkdownRepository(settings))
    knowledge = Knowledge(title="增长率", category=["行测", "资料分析", "增长"])
    mastery = service.get(knowledge)
    assert mastery.score == 0.3
    assert mastery.confidence == 0.4
    computed = service.compute(mastery)
    assert computed.score == 0.3


def test_review_correct_raises_mastery(settings):
    service = MasteryService(MarkdownRepository(settings))
    knowledge = Knowledge(title="增长率", category=["行测", "资料分析", "增长"])
    mastery = service.on_review(knowledge, correct=True)
    assert mastery.review_count == 1
    assert mastery.correct_count == 1
    assert mastery.mistake_count == 0
    assert mastery.score > 0.3
    assert mastery.last_review


def test_review_wrong_lowers_than_correct(settings):
    service = MasteryService(MarkdownRepository(settings))
    knowledge = Knowledge(title="增长率", category=["行测", "资料分析", "增长"])
    wrong = service.on_review(knowledge, correct=False)
    assert wrong.mistake_count == 1
    assert wrong.score < service.compute(MasteryInfo(correct_count=1, review_count=1)).score


def test_mistake_feedback(settings):
    service = MasteryService(MarkdownRepository(settings))
    knowledge = Knowledge(title="增长率", category=["行测", "资料分析", "增长"])
    mastery = service.on_mistake(knowledge)
    assert mastery.mistake_count == 1
    assert mastery.score < 0.5


def test_interval_progression():
    assert interval_days(MasteryInfo(review_count=0)) == 1
    assert interval_days(MasteryInfo(review_count=1)) == 2
    assert interval_days(MasteryInfo(review_count=2)) == 4
    assert interval_days(MasteryInfo(review_count=5)) == 30
    assert interval_days(MasteryInfo(review_count=99)) == 60  # 封顶


def test_overdue_days():
    mastery = MasteryInfo(review_count=2, last_review=(date.today() - timedelta(days=10)).isoformat())
    # 间隔 4 天，已过 10 天 → 逾期 6 天
    assert overdue_days(mastery) == 6


def test_review_score_mistake_factor():
    today = date.today()
    # 两者都在间隔到期日（interval=4 天，last_review=4 天前 → overdue 因子一致），
    # 此时 mistake_factor 拉开差距（第 40 节）
    clean = Knowledge(title="A", category=["行测"], importance=5, status=KnowledgeStatus.PUBLISHED)
    with_mistake = Knowledge(title="B", category=["行测"], importance=5, status=KnowledgeStatus.PUBLISHED)
    last = (today - timedelta(days=4)).isoformat()
    mastery_clean = MasteryInfo(review_count=2, correct_count=2, last_review=last)
    mastery_mistake = MasteryInfo(review_count=2, correct_count=1, mistake_count=3, last_review=last)

    score_clean, _ = review_score(clean, mastery_clean, today)
    score_mistake, _ = review_score(with_mistake, mastery_mistake, today)
    assert score_mistake > score_clean  # 错题多的知识优先复习（第 40 节）

    # 逾期显著提高评分
    overdue_mastery = MasteryInfo(review_count=0, last_review=(today - timedelta(days=30)).isoformat())
    score_overdue, _ = review_score(clean, overdue_mastery, today)
    assert score_overdue > score_clean


def test_reviewable_excludes_candidate_and_deprecated():
    assert is_reviewable(Knowledge(title="A", status=KnowledgeStatus.PUBLISHED))
    assert is_reviewable(Knowledge(title="A", status=KnowledgeStatus.VERIFIED))
    assert not is_reviewable(Knowledge(title="A", status=KnowledgeStatus.CANDIDATE))
    assert not is_reviewable(Knowledge(title="A", status=KnowledgeStatus.DEPRECATED))
