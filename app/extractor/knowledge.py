"""知识提取器（PROJECT_PLAN.md 第 27 节）。

从 Codex / ZCode 对话、笔记、资料中提取 KnowledgeCandidate。
LLM 可用时走 LLM；不可用时走规则回退（离线可用，测试用 Mock）。
"""

from __future__ import annotations

import logging
import re

from app.core.enums import KnowledgeType
from app.core.exceptions import LLMError
from app.llm.client import LLMClient
from app.llm.prompts import extract_prompt, taxonomy_summary
from app.llm.schemas import KnowledgeCandidateLLM
from app.models.knowledge import KnowledgeCandidate
from app.services.taxonomy import TaxonomyStore

logger = logging.getLogger("gwyiki.extractor")

_TITLE_MAX = 30


class KnowledgeExtractor:
    """内容 → KnowledgeCandidate 列表。"""

    def __init__(self, llm: LLMClient | None = None, taxonomy: TaxonomyStore | None = None) -> None:
        self.llm = llm
        self.taxonomy = taxonomy

    # ---------- 主入口 ----------

    def extract(self, text: str, source: str = "") -> list[KnowledgeCandidate]:
        """从文本中提取知识候选。"""
        text = (text or "").strip()
        if not text:
            return []
        if self.llm and self.llm.is_available():
            try:
                candidates = self._extract_by_llm(text)
                if candidates:
                    for c in candidates:
                        c.source = source
                    return candidates
            except LLMError as exc:
                logger.warning("LLM 提取失败，回退规则提取: %s", exc)
        return self._rule_fallback(text, source)

    # ---------- LLM ----------

    def _extract_by_llm(self, text: str) -> list[KnowledgeCandidate]:
        taxonomy_text = taxonomy_summary(self.taxonomy) if self.taxonomy else "（未加载分类树）"
        items = self.llm.chat_json_array(
            "你是江苏省考知识提取器。",
            extract_prompt(text, taxonomy_text),
            KnowledgeCandidateLLM,
        )
        candidates: list[KnowledgeCandidate] = []
        for item in items or []:
            if not item.title.strip():
                continue
            try:
                ktype = KnowledgeType(item.type)
            except ValueError:
                ktype = KnowledgeType.CONCEPT
            candidates.append(
                KnowledgeCandidate(
                    title=item.title.strip(),
                    category=item.category or [],
                    type=ktype,
                    summary=item.summary,
                    core_points=item.core_points,
                    formulas=item.formulas,
                    common_mistakes=item.common_mistakes,
                    related_knowledge=item.related_knowledge,
                    prerequisites=item.prerequisites,
                    confidence=item.confidence,
                )
            )
        return candidates

    # ---------- 规则回退 ----------

    def _rule_fallback(self, text: str, source: str) -> list[KnowledgeCandidate]:
        """离线规则：按空行分段，每段生成一个候选。"""
        segments = re.split(r"\n\s*\n", text)
        candidates: list[KnowledgeCandidate] = []
        for segment in segments:
            lines = [line.strip() for line in segment.splitlines() if line.strip()]
            if not lines:
                continue
            title = lines[0]
            if len(title) > _TITLE_MAX:
                # 优先在标点处截断，得到较自然的标题
                for punct in ("，", "。", "；", "！", "？", "：", "、"):
                    idx = title.find(punct)
                    if 4 < idx <= _TITLE_MAX:
                        title = title[:idx]
                        break
                else:
                    title = title[:_TITLE_MAX]
            core_points = lines[1:9] if len(lines) > 1 else []
            summary = lines[1][:300] if len(lines) > 1 else ""
            candidates.append(
                KnowledgeCandidate(
                    title=title,
                    summary=summary,
                    core_points=core_points,
                    confidence=0.5,
                    source=source,
                )
            )
        return candidates
