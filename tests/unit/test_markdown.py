"""Markdown 仓库往返测试（第 13 节格式）。"""

from __future__ import annotations

from app.core.enums import KnowledgeStatus, KnowledgeType
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository


def test_write_and_read_roundtrip(settings):
    repo = MarkdownRepository(settings)
    knowledge = Knowledge(
        title="增长率",
        category=["行测", "资料分析", "增长"],
        type=KnowledgeType.CONCEPT,
        summary="增长率定义",
        difficulty=2,
        importance=5,
        status=KnowledgeStatus.PUBLISHED,
        tags=["资料分析", "增长率"],
    )
    path = repo.write(knowledge)
    # 验收 A：knowledge/行测/资料分析/增长/增长率.md
    assert path.name == "增长率.md"
    assert path.parent.name == "增长"
    assert "行测" in path.parts and "资料分析" in path.parts

    loaded = repo.require(knowledge.id)
    assert loaded.title == "增长率"
    assert loaded.category == ["行测", "资料分析", "增长"]
    assert loaded.type == KnowledgeType.CONCEPT
    assert loaded.importance == 5
    assert loaded.tags == ["资料分析", "增长率"]
    assert loaded.created_at == loaded.updated_at


def test_render_frontmatter_fields(settings):
    repo = MarkdownRepository(settings)
    knowledge = Knowledge(title="基期量", category=["行测", "资料分析", "增长"])
    rendered = repo.render(knowledge)
    assert rendered.startswith("---\n")
    assert "id:" in rendered
    assert "title: 基期量" in rendered
    assert "category:" in rendered
    assert "## 1. 定义" in rendered
    assert "## 8. 复习记录" in rendered


def test_get_by_title_and_slug(settings):
    repo = MarkdownRepository(settings)
    repo.write(Knowledge(title="百分点", category=["行测", "资料分析"]))
    assert repo.get("百分点") is not None
    assert repo.get("") is None  # 空引用
    all_knowledge = repo.get_all()
    assert len(all_knowledge) == 1
    assert all_knowledge[0].file_path == "行测/资料分析/百分点.md"


def test_content_roundtrip(settings):
    repo = MarkdownRepository(settings)
    knowledge = Knowledge(title="截位直除", category=["行测", "资料分析"], content="# 截位直除\n\n方法说明")
    repo.write(knowledge)
    loaded = repo.require(knowledge.id)
    assert "方法说明" in loaded.content
