"""校验器测试（第 44/59 节）。"""

from __future__ import annotations

from app.extractor.validator import Validator
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository
from app.services.taxonomy import TaxonomyStore


def test_invalid_category_issue(settings):
    markdown = MarkdownRepository(settings)
    validator = Validator(TaxonomyStore(settings), markdown)
    knowledge = Knowledge(title="未知知识", category=["行测", "不存在的分类"])
    issues = validator.validate_knowledge(knowledge)
    categories = [i.category for i in issues]
    assert "taxonomy" in categories


def test_missing_id_issue(settings):
    markdown = MarkdownRepository(settings)
    validator = Validator(TaxonomyStore(settings), markdown)
    knowledge = Knowledge(title="缺 id 的知识", category=["行测"], id="")
    issues = validator.validate_knowledge(knowledge)
    assert any(i.severity == "error" and "id" in i.message for i in issues)


def test_broken_link_warning(settings):
    markdown = MarkdownRepository(settings)
    validator = Validator(TaxonomyStore(settings), markdown)
    knowledge = Knowledge(title="增长率", category=["行测", "资料分析", "增长"], related=["不存在的知识"])
    issues = validator.validate_knowledge(knowledge)
    assert any(i.category == "link" for i in issues)


def test_validate_all_ok(settings):
    markdown = MarkdownRepository(settings)
    markdown.write(Knowledge(title="增长率", category=["行测", "资料分析", "增长"], related=["增长量"]))
    validator = Validator(TaxonomyStore(settings), markdown)
    issues = validator.validate_all()
    errors = [i for i in issues if i.severity == "error"]
    # 增长量 未创建，related 指向不存在 → link 警告；不构成 error
    assert not errors
