"""集成测试：Web UI（PROJECT_PLAN.md 第 35-38 节 / Milestone 6）。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.enums import MistakeType, ReviewResult
from app.web.server import create_app
from app.services.knowledge import KnowledgeService
from app.services.mistake import MistakeService
from app.services.question import QuestionService


@pytest.fixture
def client(settings):
    """基于临时项目目录的 Web 应用。"""
    service = KnowledgeService(settings)
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"], summary="增长率是核心概念")
    service.add("增长量", auto_classify=False, category=["行测", "资料分析", "增长"])
    service.add_relation("增长率", "增长量")
    QuestionService(settings).add("增长率相关题目", year=2025, category=["行测", "资料分析"], knowledge=["增长率"])
    MistakeService(settings).add(question_id="q2025-001", knowledge_ref="增长率", reason="混淆概念", mistake_type=MistakeType.CONCEPT_ERROR)
    app = create_app(settings)
    return TestClient(app)


def test_dashboard(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Dashboard" in resp.text
    assert "知识点" in resp.text


def test_knowledge_list_and_filter(client):
    resp = client.get("/knowledge")
    assert resp.status_code == 200
    assert "增长率" in resp.text

    # 第 37 节：搜索过滤（局部表格）
    resp = client.get("/knowledge/table", params={"q": "增长量"})
    assert resp.status_code == 200
    assert "增长量" in resp.text
    assert "增长率" not in resp.text

    # 分类过滤
    resp = client.get("/knowledge/table", params={"category": "行测/资料分析"})
    assert resp.status_code == 200
    assert "增长率" in resp.text

    # 掌握度过滤（未复习 score=0.3 < 0.5 → 空）
    resp = client.get("/knowledge/table", params={"mastery_min": "0.5"})
    assert resp.status_code == 200
    assert "没有符合条件" in resp.text


def test_knowledge_detail_and_review_post(client):
    from app.learning.review import ReviewEngine

    resp = client.get("/knowledge/xingce-ziliaofenxi-zengzhang-zengzhanglv")
    assert resp.status_code == 200
    assert "增长率是核心概念" in resp.text
    assert "对应题目" in resp.text
    assert "q2025-001" in resp.text

    # 记录复习（第 39 节）
    resp = client.post(
        "/knowledge/xingce-ziliaofenxi-zengzhang-zengzhanglv/review",
        data={"result": "correct", "confidence": "0.9"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    mastery = ReviewEngine(settings=client.app.state.services.settings).mastery.get(
        client.app.state.services.knowledge.get("增长率")
    )
    assert mastery.review_count == 1
    assert mastery.correct_count == 1


def test_questions_pages(client):
    resp = client.get("/questions")
    assert resp.status_code == 200
    assert "q2025-001" in resp.text

    resp = client.get("/questions/q2025-001")
    assert resp.status_code == 200
    assert "增长率相关题目" in resp.text
    assert "查看答案" in resp.text


def test_mistakes_pages(client):
    resp = client.get("/mistakes")
    assert resp.status_code == 200
    assert "混淆概念" in resp.text

    resp = client.get("/mistakes?resolved=no")
    assert resp.status_code == 200
    assert "混淆概念" in resp.text

    # 详情 + 解决
    mistake = client.app.state.services.mistake.list()[0]
    resp = client.get(f"/mistakes/{mistake.id}")
    assert resp.status_code == 200

    resp = client.post(f"/mistakes/{mistake.id}/resolve", follow_redirects=False)
    assert resp.status_code == 303
    assert client.app.state.services.mistake.get(mistake.id).resolved is True


def test_graph_api(client):
    resp = client.get("/api/graph")
    assert resp.status_code == 200
    data = resp.json()
    kinds = {n["kind"] for n in data["nodes"]}
    assert {"knowledge", "category", "question", "mistake"} <= kinds
    # 知识 -tested_by-> 题目
    tested = [e for e in data["edges"] if e["type"] == "tested_by"]
    assert tested


def test_graph_page(client):
    resp = client.get("/graph")
    assert resp.status_code == 200
    assert "graph.js" in resp.text


def test_review_page(client):
    resp = client.get("/review")
    assert resp.status_code == 200
    assert "今日复习" in resp.text


def test_search_page(client):
    resp = client.get("/search", params={"q": "增长率"})
    assert resp.status_code == 200
    assert "增长率" in resp.text


def test_inbox_page(client):
    resp = client.get("/inbox")
    assert resp.status_code == 200
    assert "Inbox" in resp.text


def test_settings_page(client):
    resp = client.get("/settings")
    assert resp.status_code == 200
    assert "知识库统计" in resp.text


def test_not_found(client):
    resp = client.get("/knowledge/not-exist-slug")
    assert resp.status_code == 404
