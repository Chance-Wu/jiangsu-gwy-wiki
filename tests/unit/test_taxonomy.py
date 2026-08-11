"""分类体系加载测试。"""

from __future__ import annotations

from app.services.taxonomy import TaxonomyStore


def test_subjects_fixed(settings):
    store = TaxonomyStore(settings)
    assert store.subjects == ["行测", "申论", "公基", "江苏特色"]


def test_category_paths_valid(settings):
    store = TaxonomyStore(settings)
    assert store.get(("行测", "资料分析", "增长")) is not None
    assert store.get(("行测", "资料分析", "增长", "增长率")) is not None
    assert store.get(("申论", "大作文")) is not None
    assert store.get(("江苏特色", "江苏时政")) is not None
    assert store.get(("行测", "不存在的分类")) is None


def test_children_and_descendants(settings):
    store = TaxonomyStore(settings)
    children = store.children(("行测", "资料分析"))
    names = {c.name for c in children}
    assert {"增长", "比重", "百分点", "混合增长率"} <= names
    descendants = store.descendants(("行测", "资料分析"))
    assert all(c.path[0] == "行测" and c.path[1] == "资料分析" for c in descendants)


def test_resolve_prefix(settings):
    store = TaxonomyStore(settings)
    cat = store.resolve(["行测", "资料分析", "增长", "不存在的子节点"])
    assert cat is not None
    assert cat.path_str == "行测/资料分析/增长"
