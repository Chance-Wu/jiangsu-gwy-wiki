"""知识模型：Knowledge（正式知识）与 KnowledgeCandidate（AI 候选，第 16 节）。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.core.enums import KnowledgeStatus, KnowledgeType, RelationType
from app.models.review import MasteryInfo

# Markdown Frontmatter 中出现的字段（用于校验），见 PROJECT_PLAN.md 第 13 节
KNOWLEDGE_FRONTMATTER_FIELDS = {
    "id",
    "title",
    "category",
    "type",
    "difficulty",
    "importance",
    "status",
    "tags",
    "verified",
    "confidence",
    "created_at",
    "updated_at",
    "related",
    "relations",
    "mastery",
    "summary",
    "source",
    "generated_by",
}


class RelationRef(BaseModel):
    """frontmatter 中的一条显式关系（类型化，第 17 节）。"""

    target: str = ""  # 目标知识标题或 slug
    type: RelationType = RelationType.RELATED
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class Knowledge(BaseModel):
    """一个知识点（对应一个 Markdown 文件，第 3.4 节 Knowledge Atomicity）。"""

    id: str = ""  # slug，frontmatter 必填
    title: str = ""
    category: list[str] = Field(default_factory=list)  # 完整分类路径
    type: KnowledgeType = KnowledgeType.CONCEPT
    summary: str = ""
    content: str = ""  # 正文（不含 frontmatter）
    difficulty: int = Field(default=2, ge=1, le=5)
    importance: int = Field(default=3, ge=1, le=5)
    status: KnowledgeStatus = KnowledgeStatus.PUBLISHED
    tags: list[str] = Field(default_factory=list)
    source: str = ""
    verified: bool = False
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    generated_by: str = "manual"
    created_at: str = ""
    updated_at: str = ""
    related: list[str] = Field(default_factory=list)  # 关联知识（标题或 slug）
    relations: list[RelationRef] = Field(default_factory=list)  # 显式类型化关系
    mastery: MasteryInfo | None = None  # 掌握度（第 21 节），复习/错题后动态更新
    file_path: str = ""  # 相对 knowledge/ 的路径，不入 frontmatter

    @field_validator("category", "tags", "related", mode="before")
    @classmethod
    def _coerce_lists(cls, value: Any) -> Any:
        # 兼容 YAML 中把单个字符串当作单元素列表的写法
        if isinstance(value, str):
            return [value]
        return value

    @property
    def category_path(self) -> str:
        return "/".join(self.category)

    def to_frontmatter(self) -> dict[str, Any]:
        """输出用于 Markdown Frontmatter 的纯字典。"""
        data = self.model_dump(mode="json", exclude={"content", "file_path"})
        return {k: v for k, v in data.items() if v not in ("", [], None)}


class KnowledgeCandidate(BaseModel):
    """AI 提取的候选知识（第 16 节）。不直接创建正式知识，先验证后落盘。"""

    title: str = ""
    category: list[str] = Field(default_factory=list)
    type: KnowledgeType = KnowledgeType.CONCEPT
    summary: str = ""
    core_points: list[str] = Field(default_factory=list)
    formulas: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    related_knowledge: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    difficulty: int = Field(default=2, ge=1, le=5)
    importance: int = Field(default=3, ge=1, le=5)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    source: str = ""

    @property
    def is_empty(self) -> bool:
        return not self.title.strip() and not self.core_points

    def build_content(self) -> str:
        """按第 13 节正文结构把候选组装成 Markdown 正文。"""
        sections: list[str] = [f"# {self.title}", ""]

        def add_section(header: str, items: list[str]) -> None:
            if not items:
                return
            sections.append(f"## {header}")
            sections.append("")
            for item in items:
                item = item.strip()
                if not item:
                    continue
                if item.startswith(("-", "1.", "2.", "*")):
                    sections.append(item)
                else:
                    sections.append(f"- {item}")
            sections.append("")

        if self.summary:
            sections.append("## 1. 定义")
            sections.append("")
            sections.append(self.summary.strip())
            sections.append("")
        add_section("2. 核心公式", self.formulas)
        add_section("3. 常见题型", self.core_points)
        add_section("4. 易错点", self.common_mistakes)
        sections.append("## 7. 关联知识")
        sections.append("")
        if self.related_knowledge:
            for ref in self.related_knowledge:
                sections.append(f"- [[{ref.strip()}]]")
        else:
            sections.append("- 待补充")
        sections.append("")
        sections.append("## 8. 复习记录")
        sections.append("")
        sections.append("<!-- 复习记录由 Review Engine 维护（V1） -->")
        return "\n".join(sections).strip() + "\n"
