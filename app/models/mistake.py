"""错题模型（PROJECT_PLAN.md 第 20 节）。

目录：mistakes/<科目>/<id>.md
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.core.enums import MistakeType

MISTAKE_FRONTMATTER_FIELDS = {
    "id",
    "question_id",
    "knowledge_id",
    "mistake_type",
    "reason",
    "correction",
    "review_count",
    "resolved",
    "subject",
    "created_at",
    "updated_at",
}


class Mistake(BaseModel):
    """一条错题记录（对应 mistakes/ 下的一个 Markdown 文件）。"""

    id: str = ""  # 形如 ms-20260811-001
    question_id: str = ""  # 对应题目的 id（可为空）
    knowledge_id: str = ""  # 对应知识点（slug 或标题，可为空）
    mistake_type: MistakeType = MistakeType.UNKNOWN
    reason: str = ""  # 为什么错
    correction: str = ""  # 正确方法 / 如何避免
    review_count: int = Field(default=0, ge=0)
    resolved: bool = False
    subject: str = "未分类"
    created_at: str = ""
    updated_at: str = ""
    file_path: str = ""  # 不入 frontmatter

    @field_validator("question_id", "knowledge_id", mode="before")
    @classmethod
    def _empty_to_str(cls, value: Any) -> Any:
        if value is None:
            return ""
        return value

    def to_frontmatter(self) -> dict[str, Any]:
        data = self.model_dump(mode="json", exclude={"file_path"})
        return {k: v for k, v in data.items() if v not in ("", [], None)}
