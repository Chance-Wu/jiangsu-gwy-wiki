"""题目模型（PROJECT_PLAN.md 第 19 节）。

目录：questions/<科目>/<模块>/<年份>/NNN.md
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.core.enums import QuestionType

QUESTION_FRONTMATTER_FIELDS = {
    "id",
    "year",
    "province",
    "subject",
    "module",
    "category",
    "question_type",
    "difficulty",
    "source",
    "knowledge",
    "created_at",
    "updated_at",
}


class Question(BaseModel):
    """一道题目（对应 questions/ 下的一个 Markdown 文件）。"""

    id: str = ""  # 形如 q2025-001
    year: int = 0
    province: str = "江苏"
    subject: str = ""  # 行测 / 申论 / 公基 / 江苏特色
    module: str = ""  # 例如 资料分析
    category: list[str] = Field(default_factory=list)  # 分类路径（taxonomy）
    question_type: QuestionType = QuestionType.SINGLE
    difficulty: int = Field(default=3, ge=1, le=5)
    content: str = ""  # 题干
    answer: str = ""
    analysis: str = ""  # 解析
    source: str = ""
    knowledge: list[str] = Field(default_factory=list)  # 关联知识点（标题或 slug，tested_by）
    created_at: str = ""
    updated_at: str = ""
    file_path: str = ""  # 不入 frontmatter

    @field_validator("knowledge", "category", mode="before")
    @classmethod
    def _coerce_lists(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [value]
        return value

    @property
    def category_path(self) -> str:
        return "/".join(self.category)

    def to_frontmatter(self) -> dict[str, Any]:
        data = self.model_dump(mode="json", exclude={"file_path"})
        return {k: v for k, v in data.items() if v not in ("", [], None)}
