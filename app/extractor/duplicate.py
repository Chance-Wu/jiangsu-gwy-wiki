"""去重机制（PROJECT_PLAN.md 第 29/30 节）。

判断维度：标题相似 / 内容相似。发现同簇知识时「建议合并」，而不是自动创建多个。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.core.text import text_similarity, title_similarity
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository

logger = logging.getLogger("gwyiki.duplicate")

# 标题相似度阈值：>= 视为重复
TITLE_MATCH_THRESHOLD = 0.75
# 标题相似度阈值：>= 建议合并
MERGE_THRESHOLD = 0.9
# 内容相似度阈值
CONTENT_MATCH_THRESHOLD = 0.8


@dataclass
class DuplicateMatch:
    """与已有知识的一条重复匹配。"""

    existing: Knowledge
    similarity: float
    reason: str
    suggest_merge: bool = False


class DuplicateDetector:
    """在添加/提取知识前检测重复（第 29 节）。"""

    def __init__(self, markdown: MarkdownRepository) -> None:
        self.markdown = markdown

    def check(self, title: str, content: str = "") -> list[DuplicateMatch]:
        """检查新知识是否与库中已有知识重复。"""
        matches: list[DuplicateMatch] = []
        for existing in self.markdown.get_all():
            sim = title_similarity(title, existing.title)
            reason = ""
            if sim >= TITLE_MATCH_THRESHOLD:
                reason = f"标题相似度 {sim:.2f}"
                matches.append(
                    DuplicateMatch(
                        existing=existing,
                        similarity=sim,
                        reason=reason,
                        suggest_merge=sim >= MERGE_THRESHOLD,
                    )
                )
                continue
            if content and existing.content:
                content_sim = text_similarity(content, existing.content)
                if content_sim >= CONTENT_MATCH_THRESHOLD:
                    matches.append(
                        DuplicateMatch(
                            existing=existing,
                            similarity=content_sim,
                            reason=f"内容相似度 {content_sim:.2f}",
                            suggest_merge=content_sim >= 0.9,
                        )
                    )
        matches.sort(key=lambda m: m.similarity, reverse=True)
        return matches

    def find_all_pairs(self) -> list[tuple[Knowledge, Knowledge, float]]:
        """全库扫描重复标题对（供 validate / 合并建议）。"""
        knowledges = self.markdown.get_all()
        pairs: list[tuple[Knowledge, Knowledge, float]] = []
        for i, a in enumerate(knowledges):
            for b in knowledges[i + 1 :]:
                sim = title_similarity(a.title, b.title)
                if sim >= TITLE_MATCH_THRESHOLD:
                    pairs.append((a, b, sim))
        return pairs
