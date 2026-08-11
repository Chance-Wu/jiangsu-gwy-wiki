"""分类器测试（第 28 节优先级）。"""

from __future__ import annotations

from app.extractor.category import CategoryClassifier
from app.services.taxonomy import TaxonomyStore


def classify(settings, title, content=""):
    return CategoryClassifier(TaxonomyStore(settings)).classify(title, content)


def test_growth_rate_classifies_to_growth(settings):
    """验收 C：增长率 → 行测/资料分析/增长"""
    assert classify(settings, "增长率") == ["行测", "资料分析", "增长"]


def test_growth_amount_classifies_to_growth(settings):
    assert classify(settings, "增长量") == ["行测", "资料分析", "增长"]


def test_arithmetic_sequence(settings):
    # 数列 是叶子节点，归到父级 数量关系（与增长率 → 增长 同理）
    assert classify(settings, "等差数列求和公式") == ["行测", "数量关系"]


def test_graph_reasoning(settings):
    assert classify(settings, "图形推理") == ["行测", "判断推理"]


def test_shenlun_essay(settings):
    assert classify(settings, "大作文开头写作技巧") == ["申论", "大作文"]


def test_jiangsu_features(settings):
    # 江苏特色 为扁平树，保留叶子分类粒度
    assert classify(settings, "江苏省情") == ["江苏特色", "江苏省情"]


def test_default_subject(settings):
    path = classify(settings, "随便一个陌生知识点")
    assert path and path[0] == "行测"


def test_content_keywords(settings):
    """标题无节点名时，从内容关键词分类。"""
    assert classify(settings, "资料分析", "比重与平均数计算方法") == ["行测", "资料分析"]
