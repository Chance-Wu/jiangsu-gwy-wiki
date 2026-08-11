"""关系提取（PROJECT_PLAN.md 第 17/27 节）。

规则优先：候选中的 prerequisites → prerequisite、related_knowledge → related；
内容中提到的其他知识标题 → related。LLM 作为增强手段。
"""

from __future__ import annotations

import logging

from app.core.enums import RelationType
from app.core.exceptions import LLMError
from app.llm.client import LLMClient
from app.llm.prompts import relation_prompt
from app.llm.schemas import RelationSuggestionLLM
from app.models.knowledge import Knowledge, KnowledgeCandidate
from app.models.relation import RelationSuggestion
from app.repository.markdown import MarkdownRepository

logger = logging.getLogger("gwyiki.relation")


class RelationExtractor:
    """从候选知识与正文中提取关系建议。"""

    def __init__(self, llm: LLMClient | None = None, markdown: MarkdownRepository | None = None) -> None:
        self.llm = llm
        self.markdown = markdown

    # ---------- 规则 ----------

    def from_candidate(self, candidate: KnowledgeCandidate) -> list[RelationSuggestion]:
        """候选的 prerequisites / related_knowledge → 关系建议。"""
        suggestions: list[RelationSuggestion] = []
        for ref in candidate.prerequisites:
            suggestions.append(
                RelationSuggestion(
                    source_id=candidate.title,
                    target_id=ref,
                    relation_type=RelationType.PREREQUISITE,
                    confidence=candidate.confidence,
                    reason="候选知识 prerequisites",
                )
            )
        for ref in candidate.related_knowledge:
            suggestions.append(
                RelationSuggestion(
                    source_id=candidate.title,
                    target_id=ref,
                    relation_type=RelationType.RELATED,
                    confidence=candidate.confidence,
                    reason="候选知识 related_knowledge",
                )
            )
        return suggestions

    def from_content(self, knowledge: Knowledge, all_knowledge: list[Knowledge]) -> list[RelationSuggestion]:
        """正文中出现其他知识标题 → related 建议。"""
        suggestions: list[RelationSuggestion] = []
        text = f"{knowledge.title} {knowledge.summary} {knowledge.content}"
        for other in all_knowledge:
            if other.id == knowledge.id or other.title == knowledge.title:
                continue
            if other.title and other.title in text:
                suggestions.append(
                    RelationSuggestion(
                        source_id=knowledge.id,
                        target_id=other.title,
                        relation_type=RelationType.RELATED,
                        confidence=0.7,
                        reason="正文提及",
                    )
                )
        return suggestions

    # ---------- LLM ----------

    def enhance(self, knowledge: Knowledge, all_knowledge: list[Knowledge]) -> list[RelationSuggestion]:
        """LLM 增强：从候选知识中挑出更有意义的关系。"""
        if not (self.llm and self.llm.is_available()):
            return []
        known_titles = [k.title for k in all_knowledge]
        try:
            result = self.llm.chat_json(
                "你是江苏省考知识图谱构建助手。",
                relation_prompt(knowledge.title, knowledge.content, known_titles),
                RelationSuggestionLLM,
            )
        except LLMError as exc:
            logger.warning("LLM 关系提取失败: %s", exc)
            return []
        suggestions: list[RelationSuggestion] = []
        for item in result.relations if result else []:
            try:
                rel_type = RelationType(item.type)
            except ValueError:
                rel_type = RelationType.RELATED
            suggestions.append(
                RelationSuggestion(
                    source_id=knowledge.id,
                    target_id=item.target,
                    relation_type=rel_type,
                    confidence=0.6,
                    reason=item.reason,
                )
            )
        return suggestions
