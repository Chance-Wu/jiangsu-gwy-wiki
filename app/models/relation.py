"""知识关系模型（PROJECT_PLAN.md 第 17/18 节）。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.enums import RelationType


class KnowledgeRelation(BaseModel):
    """一条已持久化的知识关系。"""

    id: int | None = None
    source_id: str = ""  # 知识 slug
    target_id: str = ""  # 知识 slug
    relation_type: RelationType = RelationType.RELATED
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    created_at: str = ""


class RelationSuggestion(BaseModel):
    """提取器给出的关系建议（待人工/管道确认）。"""

    source_id: str = ""
    target_id: str = ""
    relation_type: RelationType = RelationType.RELATED
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    reason: str = ""
