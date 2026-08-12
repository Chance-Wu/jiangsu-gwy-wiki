"""集成测试：题库 / 错题 / 掌握度 / 复习（PROJECT_PLAN.md Milestone 5）。"""

from __future__ import annotations

import json
from datetime import date

from app.collector.base import InboxStore
from app.core.enums import MistakeType, QuestionType, ReviewResult
from app.learning.review import ReviewEngine
from app.services.knowledge import KnowledgeService
from app.services.mistake import MistakeService
from app.services.question import QuestionService


def test_question_add_flow(settings):
    """题目：Markdown 落盘 + SQLite 索引 + question_created 事件。"""
    service = QuestionService(settings)
    question = service.add(
        "2024年某省粮食产量同比增长 3.2%，问增长率是多少？",
        year=2024,
        category=["行测", "资料分析"],
        qtype=QuestionType.SINGLE,
        difficulty=3,
        answer="B",
        analysis="增长率 = 增长量 / 基期量",
        knowledge=["增长率"],
    )
    assert question.id == "q2024-001"
    file_path = settings.abs_path(settings.questions_dir) / "行测" / "资料分析" / "2024" / "001.md"
    assert file_path.exists()

    listed = service.list()
    assert len(listed) == 1
    assert listed[0].knowledge == ["增长率"]

    # question_created 事件（第 55 节）
    events = [e for _, e in InboxStore(settings).list()]
    assert any(e.event_type.value == "question_created" for e in events)


def test_question_graph_tested_by(settings, service):
    """题目关联知识 → 图谱 tested_by 边（第 17/18 节）。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    QuestionService(settings).add("关于增长率的题目", year=2025, category=["行测", "资料分析"], knowledge=["增长率"])

    from app.services.graph import GraphService

    graph = GraphService(service.sqlite, service.taxonomy, settings).build()
    knowledge_id = service.get("增长率").id
    assert graph.has_edge(knowledge_id, "q:q2025-001")
    assert graph.nodes["q:q2025-001"]["kind"] == "question"


def test_mistake_add_feeds_back_mastery(settings, service):
    """错题 → 知识点掌握度反馈（错误次数 +1，第 20/21 节）。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    mistake, knowledge_title = MistakeService(settings).add(
        question_id="q2025-001",
        knowledge_ref="增长率",
        mistake_type=MistakeType.CONCEPT_ERROR,
        reason="把增长量与增长率混淆",
        correction="增长量是绝对量，增长率是相对量",
    )
    assert knowledge_title == "增长率"
    assert mistake.id.startswith("ms-")

    # Markdown 落盘
    file_path = settings.abs_path(settings.mistakes_dir) / "行测" / f"{mistake.id}.md"
    assert file_path.exists()

    # 掌握度反馈
    knowledge = service.get("增长率")
    assert knowledge.mastery is not None
    assert knowledge.mastery.mistake_count == 1

    # SQLite 索引 + 图谱错题节点
    from app.services.graph import GraphService

    stats = service.stats()
    assert stats["mistakes"] == 1
    graph = GraphService(service.sqlite, service.taxonomy, settings).build()
    assert graph.has_node(f"m:{mistake.id}")
    assert graph.has_edge(f"m:{mistake.id}", knowledge.id)


def test_mistake_resolve(settings, service):
    mistake, _ = MistakeService(settings).add(reason="粗心算错", mistake_type=MistakeType.CARELESS)
    resolved = MistakeService(settings).resolve(mistake.id)
    assert resolved.resolved is True
    assert MistakeService(settings).list(resolved=True)
    assert MistakeService(settings).list(resolved=False) == []


def test_review_record_updates_mastery(settings, service):
    """复习记录：掌握度更新（frontmatter）+ review_record 历史（SQLite）。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    engine = ReviewEngine(settings=settings)
    mastery = engine.record("增长率", ReviewResult.CORRECT, confidence=0.8, duration=30)
    assert mastery.review_count == 1
    assert mastery.correct_count == 1
    assert mastery.last_review == date.today().isoformat()

    # frontmatter 持久化（第 21 节）
    persisted = service.get("增长率")
    assert persisted.mastery is not None
    assert persisted.mastery.score == mastery.score

    # 历史记录
    records = engine.review_records("增长率")
    assert len(records) == 1
    assert records[0].result == ReviewResult.CORRECT
    assert records[0].duration == 30


def test_review_today_prioritizes_weak(settings, service):
    """今日复习列表：薄弱知识优先（第 39/40 节）。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"], importance=5)
    service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"], importance=3)
    engine = ReviewEngine(settings=settings)
    engine.record("增长率", ReviewResult.CORRECT)  # 增长率复习过，掌握度上升
    # 增长量 从未复习（score 0.3，weakness 高）

    items = engine.today(limit=5, include_all=True)
    titles = [item.title for item in items]
    assert "增长量" in titles
    # 未复习/更薄弱的知识评分更高，排在前列
    assert items[0].title == "增长量"


def test_rebuild_keeps_questions_mistakes_mastery(settings, service):
    """重建索引：题目/错题从 Markdown 恢复；掌握度持久化不丢失（第 56/68 节）。"""
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    QuestionService(settings).add("测试题目", year=2024, category=["行测", "资料分析"])
    MistakeService(settings).add(question_id="q2024-001", reason="测试错题")
    ReviewEngine(settings=settings).record("增长率", ReviewResult.CORRECT)

    stats_before = service.stats()
    assert stats_before["questions"] == 1
    assert stats_before["mistakes"] == 1
    assert stats_before["review_records"] == 1

    # 删除数据库重建（第 68 节）
    settings.db_path.unlink()
    service.rebuild()

    stats_after = service.stats()
    assert stats_after["questions"] == 1  # 题目从 Markdown 恢复
    assert stats_after["mistakes"] == 1  # 错题从 Markdown 恢复
    # 掌握度持久化在 frontmatter，不丢失
    persisted = service.get("增长率")
    assert persisted.mastery is not None
    assert persisted.mastery.review_count == 1
    # review_record 是历史统计，重建后重置（掌握度不受影响）
    assert stats_after["review_records"] == 0


def test_question_sequence_ids(settings):
    """同一年份多道题按 001/002 递增（修复 next_id 目录扫描 bug）。"""
    service = QuestionService(settings)
    q1 = service.add("第一道题", year=2024, category=["行测", "资料分析"])
    q2 = service.add("第二道题", year=2024, category=["行测", "资料分析"])
    q3 = service.add("不同年份题", year=2025, category=["行测", "资料分析"])
    assert q1.id == "q2024-001"
    assert q2.id == "q2024-002"
    assert q3.id == "q2025-001"
    assert (settings.abs_path(settings.questions_dir) / "行测" / "资料分析" / "2024" / "001.md").exists()
    assert (settings.abs_path(settings.questions_dir) / "行测" / "资料分析" / "2024" / "002.md").exists()
    assert (settings.abs_path(settings.questions_dir) / "行测" / "资料分析" / "2025" / "001.md").exists()


def test_learning_statistics_weak_points(settings, service):
    from app.learning.statistics import LearningStatistics

    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"])
    ReviewEngine(settings=settings).record("增长率", ReviewResult.CORRECT)

    stats = LearningStatistics(markdown=service.markdown).overview()
    assert stats["total"] == 2
    assert stats["avg_score"] > 0.3
    assert stats["weak"][0]["title"] == "增长量"  # 未复习的最薄弱
