"""LLM 结构化输出模型（第 16 节 KnowledgeCandidate 及分类/查重/关系建议）。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class KnowledgeCandidateLLM(BaseModel):
    """AI 从对话/资料中提取的知识候选（与第 16 节 JSON 结构一致）。"""

    title: str = ""
    category: list[str] = Field(default_factory=list)
    type: str = "concept"
    summary: str = ""
    core_points: list[str] = Field(default_factory=list)
    formulas: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    related_knowledge: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class CategorySuggestionLLM(BaseModel):
    """分类建议：完整分类路径（例如 ["行测", "资料分析", "增长"]）。"""

    category: list[str] = Field(default_factory=list)
    reason: str = ""


class DuplicateSuggestionLLM(BaseModel):
    """查重建议。"""

    is_duplicate: bool = False
    duplicate_of: str = ""
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""


class RelationItemLLM(BaseModel):
    """一条关系建议。"""

    target: str = ""
    type: str = "related"
    reason: str = ""


class RelationSuggestionLLM(BaseModel):
    """知识 → 目标关系建议列表。"""

    relations: list[RelationItemLLM] = Field(default_factory=list)
