"""文本工具：slug、文件名清理、标题相似度（第 29 节去重机制）。"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

# 常见"同义后缀"：标题归一化时去除，用于去重判断
_TITLE_SUFFIXES = (
    "公式",
    "计算",
    "计算方法",
    "技巧",
    "方法",
    "详解",
    "知识点",
    "总结",
    "归纳",
    "考点",
)

_FILENAME_ILLEGAL = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def slugify(text: str) -> str:
    """生成确定性 slug：中文转拼音（PROJECT_PLAN.md 第 13 节示例风格）。

    连续中文拼接为一个拼音词，ASCII 与中文之间用 - 分隔：
    >>> slugify("增长率")
    'zengzhanglv'
    >>> slugify("2025增长率")
    '2025-zengzhanglv'
    """
    from pypinyin import Style, lazy_pinyin

    result: list[str] = []
    chinese_buffer: list[str] = []
    ascii_buffer: list[str] = []

    def flush_chinese() -> None:
        if chinese_buffer:
            result.append("".join(lazy_pinyin("".join(chinese_buffer), style=Style.NORMAL)))
            chinese_buffer.clear()

    def flush_ascii() -> None:
        if ascii_buffer:
            result.append("".join(ascii_buffer))
            ascii_buffer.clear()

    for ch in text:
        if ch.isascii():
            flush_chinese()
            if ch.isalnum() or ch in "-_":
                ascii_buffer.append(ch.lower())
        elif ch.isalpha():
            # 中日韩等字符 → 拼音缓冲
            flush_ascii()
            chinese_buffer.append(ch)
        else:
            # 全角标点等非字母字符 → 作为分词分隔符
            flush_chinese()
            flush_ascii()
    flush_chinese()
    flush_ascii()

    slug = "-".join(part for part in result if part)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug or "untitled"


def sanitize_filename(name: str) -> str:
    """清理文件名中的非法字符，供 Markdown 文件名使用。"""
    cleaned = _FILENAME_ILLEGAL.sub("-", name).strip().strip(".")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    return cleaned[:200] or "untitled"


def normalize_title(title: str) -> str:
    """去掉常见同义后缀，便于去重（增长率 ≈ 增长率公式 ≈ 增长率计算）。"""
    t = title.strip()
    for suffix in _TITLE_SUFFIXES:
        if t.endswith(suffix) and len(t) > len(suffix):
            t = t[: -len(suffix)]
            break
    return t.strip()


def title_similarity(a: str, b: str) -> float:
    """标题相似度 0~1（归一化后计算字符级相似）。

    归一化后互为子串且长度差 >= 2 的（如「增长率」⊂「混合增长率」）
    视为不同知识点并降权，避免把包含关系误判为重复（第 29 节）。
    """
    na, nb = normalize_title(a), normalize_title(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ratio = SequenceMatcher(None, na, nb).ratio()
    shorter, longer = sorted((na, nb), key=len)
    if shorter in longer and len(longer) - len(shorter) >= 2:
        ratio = min(ratio, 0.6)
    return ratio


def text_similarity(a: str, b: str) -> float:
    """文本相似度 0~1（用于内容级查重）。"""
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.strip(), b.strip()).ratio()
