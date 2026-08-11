"""掌握度与复习模型（PROJECT_PLAN.md 第 21/39/40/54 节）。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.enums import ReviewResult


class MasteryInfo(BaseModel):
    """每个知识点的掌握度（第 21 节），持久化在知识 frontmatter 的 mastery 块中。

    掌握度是动态值：随做题、错误、复习、再次正确而变。
    """

    score: float = Field(default=0.3, ge=0.0, le=1.0)  # 掌握度 0~1
    confidence: float = Field(default=0.4, ge=0.0, le=1.0)  # 置信度 0~1
    review_count: int = Field(default=0, ge=0)
    mistake_count: int = Field(default=0, ge=0)
    correct_count: int = Field(default=0, ge=0)
    last_review: str = ""  # YYYY-MM-DD，未复习为空


class ReviewRecord(BaseModel):
    """一次复习记录（第 54 节），存 SQLite review_record 表（历史数据，可重建丢失）。"""

    id: int | None = None
    knowledge_id: str = ""  # 知识 slug
    review_date: str = ""  # YYYY-MM-DD
    result: ReviewResult = ReviewResult.CORRECT
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    duration: int = Field(default=0, ge=0)  # 复习耗时（秒）
    created_at: str = ""


class ReviewItem(BaseModel):
    """今日复习列表中的一项（第 39 节）。"""

    knowledge_id: str = ""
    title: str = ""
    category: str = ""
    importance: int = 0
    mastery: MasteryInfo = MasteryInfo()
    score: float = 0.0  # 复习评分（第 40 节公式）
    due_days: int = 0  # 已逾期天数（<=0 表示未到期）
    reasons: list[str] = Field(default_factory=list)  # 评分构成说明
