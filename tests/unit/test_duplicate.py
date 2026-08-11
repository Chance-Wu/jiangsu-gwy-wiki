"""去重机制测试（第 29 节）。"""

from __future__ import annotations

import pytest

from app.core.exceptions import DuplicateKnowledgeError
from app.extractor.duplicate import DuplicateDetector
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository
from app.services.knowledge import KnowledgeService


@pytest.fixture
def repo(settings):
    return MarkdownRepository(settings)


def test_exact_duplicate_detected(settings, repo):
    repo.write(Knowledge(title="增长率", category=["行测", "资料分析", "增长"]))
    matches = DuplicateDetector(repo).check("增长率")
    assert matches and matches[0].suggest_merge


def test_similar_title_detected(settings, repo):
    repo.write(Knowledge(title="增长率公式", category=["行测", "资料分析", "增长"]))
    matches = DuplicateDetector(repo).check("增长率计算")
    assert matches


def test_distinct_knowledge_not_duplicate(settings, repo):
    repo.write(Knowledge(title="增长率", category=["行测", "资料分析", "增长"]))
    matches = DuplicateDetector(repo).check("申论大作文")
    assert not matches


def test_add_raises_on_duplicate(service):
    service.add("增长率", auto_classify=False, category=["行测", "资料分析", "增长"])
    with pytest.raises(DuplicateKnowledgeError):
        service.add("增长率计算", auto_classify=False, category=["行测", "资料分析", "增长"])
    # --force 语义
    forced = service.add(
        "增长率计算", auto_classify=False, category=["行测", "资料分析", "增长"], allow_duplicate=True
    )
    assert forced.title == "增长率计算"
