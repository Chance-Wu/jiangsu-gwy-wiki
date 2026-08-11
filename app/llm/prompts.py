"""提示词模板（PROJECT_PLAN.md 第 27/28/29 节）。"""

from __future__ import annotations

_SYSTEM_BASE = (
    "你是江苏省公务员考试知识管理助手。你的输出必须严格是合法的 JSON，"
    "不要输出 JSON 以外的任何内容，不要使用 Markdown 代码块。"
)

_SYSTEM_EXTRACT = _SYSTEM_BASE + (
    "请从用户提供的对话/笔记/资料中提取考公知识点（江苏省考：行测、申论、公基、江苏特色）。"
    "提取规则：1) 一个知识点对应一个原子主题（如『增长率』、『等差数列通项』）；"
    "2) 忽略寒暄、与考试无关的内容；3) 分类必须从给定分类树中选择，找不到时留空；"
    "4) 只输出知识本身，不要输出建议或解释。"
)

_SYSTEM_CLASSIFY = _SYSTEM_BASE + (
    "请把给定的知识分类到给定分类树中。必须只返回分类路径数组，"
    "例如 [\"行测\", \"资料分析\", \"增长\"]。若无法判断返回空数组。"
)

_SYSTEM_DEDUPE = _SYSTEM_BASE + (
    "请判断新知识与已有知识是否重复（同义标题、同知识点不同表述）。"
    "若重复，返回 duplicate_of 为已有知识的标题。"
)

_SYSTEM_RELATION = _SYSTEM_BASE + (
    "请从已知知识列表中找出与目标知识存在关系的知识，"
    "关系类型仅限：related(相关)、prerequisite(前置)、similar(相似)、contrast(对比)、derived_from(由...推导)。"
)


def extract_prompt(content: str, taxonomy_text: str) -> str:
    return (
        f"可用分类树：\n{taxonomy_text}\n\n"
        f"待提取内容：\n{content[:8000]}\n\n"
        "请以 JSON 返回数组，每个元素形如："
        '{"title": "...", "category": ["行测","资料分析"], "type": "concept|formula|method|rule|law|policy|trick|...", '
        '"summary": "...", "core_points": [...], "formulas": [...], "common_mistakes": [...], '
        '"related_knowledge": [...], "prerequisites": [...], "confidence": 0.9}'
    )


def classify_prompt(title: str, content: str, taxonomy_text: str) -> str:
    return (
        f"分类树：\n{taxonomy_text}\n\n"
        f"知识标题：{title}\n"
        f"知识内容：{content[:2000]}\n\n"
        '请以 JSON 返回 {"category": ["行测","资料分析","增长"], "reason": "..."}'
    )


def dedupe_prompt(new_title: str, new_content: str, existing_titles: list[str]) -> str:
    titles = "\n".join(f"- {t}" for t in existing_titles[:50])
    return (
        f"已有知识标题：\n{titles}\n\n"
        f"新知识标题：{new_title}\n"
        f"新知识内容：{new_content[:1000]}\n\n"
        '请以 JSON 返回 {"is_duplicate": true/false, "duplicate_of": "标题", "similarity": 0.9, "reason": "..."}'
    )


def relation_prompt(title: str, content: str, known_titles: list[str]) -> str:
    titles = "\n".join(f"- {t}" for t in known_titles[:50])
    return (
        f"目标知识：{title}\n内容：{content[:2000]}\n\n"
        f"候选知识：\n{titles}\n\n"
        '请以 JSON 返回 {"relations": [{"target": "标题", "type": "related|prerequisite|similar|contrast|derived_from", "reason": "..."}]}'
    )


def taxonomy_summary(store) -> str:
    """把分类树转成纯文本（供 prompt 使用）。"""
    lines: list[str] = []
    for cat in store.categories:
        lines.append("  " * (cat.level - 1) + "- " + cat.name)
    return "\n".join(lines)
