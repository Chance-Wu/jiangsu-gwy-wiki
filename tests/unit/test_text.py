"""文本工具测试：slug / 文件名 / 相似度。"""

from __future__ import annotations

from app.core.text import normalize_title, sanitize_filename, slugify, title_similarity


def test_slugify_chinese():
    assert slugify("增长率") == "zengzhanglv"
    assert slugify("行测") == "xingce"
    assert slugify("资料分析") == "ziliaofenxi"


def test_slugify_mixed():
    assert slugify("2025增长率") == "2025-zengzhanglv"
    assert slugify("F1赛车") == "f1-saiche"


def test_slugify_punctuation():
    """全角括号等标点应从 slug 中剔除，年份范围保留。"""
    assert slugify("法治政府建设实施纲要（2021-2025年）") == "fazhizhengfujiansheshishigangyao-2021-2025-nian"


def test_sanitize_filename():
    assert sanitize_filename("增长/率:计算*") == "增长-率-计算-"
    assert "\\" not in sanitize_filename("a\\b")


def test_title_similarity_and_normalize():
    assert title_similarity("增长率", "增长率") == 1.0
    assert title_similarity("增长率公式", "增长率计算") >= 0.7
    assert normalize_title("增长率公式") == "增长率"


def test_containment_not_duplicate():
    """包含关系降权：混合增长率 ⊃ 增长率，但不是同义（第 29 节）。"""
    assert title_similarity("混合增长率", "增长率") < 0.75
    assert title_similarity("混合增长率", "增长率") >= 0.5


def test_title_similarity_different():
    assert title_similarity("增长率", "申论大作文") < 0.4
