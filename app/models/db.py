"""SQLAlchemy ORM 表定义（PROJECT_PLAN.md 第 49-55 节）。

Markdown 是 Source of Truth，SQLite 只是索引（第 56 节）。
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass


knowledge_tag = Table(
    "knowledge_tag",
    Base.metadata,
    Column("knowledge_id", ForeignKey("knowledge.id"), primary_key=True),
    Column("tag_id", ForeignKey("tag.id"), primary_key=True),
)


class CategoryORM(Base):
    __tablename__ = "category"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    path: Mapped[str] = mapped_column(String(255), unique=True)  # 行测/资料分析/增长
    level: Mapped[int] = mapped_column(Integer, default=1)
    subject: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text, default="")

    knowledges: Mapped[list["KnowledgeORM"]] = relationship(back_populates="category")


class KnowledgeORM(Base):
    __tablename__ = "knowledge"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    type: Mapped[str] = mapped_column(String(32), default="concept")
    summary: Mapped[str] = mapped_column(Text, default="")
    category_id: Mapped[int | None] = mapped_column(ForeignKey("category.id"))
    difficulty: Mapped[int] = mapped_column(Integer, default=2)
    importance: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(32), default="published")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    file_path: Mapped[str] = mapped_column(String(400), unique=True)
    source: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[str] = mapped_column(String(10), default="")
    updated_at: Mapped[str] = mapped_column(String(10), default="")

    category: Mapped[CategoryORM | None] = relationship(back_populates="knowledges")
    tags: Mapped[list["TagORM"]] = relationship(secondary=knowledge_tag)
    relations_out: Mapped[list["KnowledgeRelationORM"]] = relationship(
        foreign_keys="KnowledgeRelationORM.source_id",
        back_populates="source",
        cascade="all, delete-orphan",
    )
    relations_in: Mapped[list["KnowledgeRelationORM"]] = relationship(
        foreign_keys="KnowledgeRelationORM.target_id",
        back_populates="target",
    )


class TagORM(Base):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)


class KnowledgeRelationORM(Base):
    __tablename__ = "knowledge_relation"
    __table_args__ = (
        UniqueConstraint("source_id", "target_id", "relation_type", name="uq_relation"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("knowledge.id"), index=True)
    target_id: Mapped[int] = mapped_column(ForeignKey("knowledge.id"), index=True)
    relation_type: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[str] = mapped_column(String(19), default="")

    source: Mapped[KnowledgeORM] = relationship(
        foreign_keys=[source_id], back_populates="relations_out"
    )
    target: Mapped[KnowledgeORM] = relationship(
        foreign_keys=[target_id], back_populates="relations_in"
    )


class EventORM(Base):
    __tablename__ = "event"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True)
    source: Mapped[str] = mapped_column(String(32))
    event_type: Mapped[str] = mapped_column(String(32))
    session_id: Mapped[str] = mapped_column(String(128), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[str] = mapped_column(String(19), default="")
    processed_at: Mapped[str | None] = mapped_column(String(19), nullable=True)


class SourceORM(Base):
    __tablename__ = "source"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    kind: Mapped[str] = mapped_column(String(32), default="unknown")


class QuestionORM(Base):
    """题目索引（第 52 节）。"""

    __tablename__ = "question"

    id: Mapped[int] = mapped_column(primary_key=True)
    qid: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # q2025-001
    year: Mapped[int] = mapped_column(Integer, default=0, index=True)
    province: Mapped[str] = mapped_column(String(32), default="江苏")
    subject: Mapped[str] = mapped_column(String(32), default="", index=True)
    module: Mapped[str] = mapped_column(String(64), default="")
    category_id: Mapped[int | None] = mapped_column(ForeignKey("category.id"))
    question_type: Mapped[str] = mapped_column(String(32), default="single")
    difficulty: Mapped[int] = mapped_column(Integer, default=3)
    content: Mapped[str] = mapped_column(Text, default="")
    answer: Mapped[str] = mapped_column(Text, default="")
    analysis: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(255), default="")
    knowledge: Mapped[str] = mapped_column(Text, default="")  # JSON 数组：关联知识点标题/slug
    file_path: Mapped[str] = mapped_column(String(400), unique=True)
    created_at: Mapped[str] = mapped_column(String(10), default="")
    updated_at: Mapped[str] = mapped_column(String(10), default="")

    category: Mapped[CategoryORM | None] = relationship()


class MistakeORM(Base):
    """错题索引（第 53 节）。"""

    __tablename__ = "mistake"

    id: Mapped[int] = mapped_column(primary_key=True)
    mid: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # ms-20260811-001
    question_id: Mapped[str] = mapped_column(String(64), default="", index=True)
    knowledge_id: Mapped[str] = mapped_column(String(160), default="", index=True)
    mistake_type: Mapped[str] = mapped_column(String(32), default="unknown")
    reason: Mapped[str] = mapped_column(Text, default="")
    correction: Mapped[str] = mapped_column(Text, default="")
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    subject: Mapped[str] = mapped_column(String(32), default="未分类")
    file_path: Mapped[str] = mapped_column(String(400), unique=True)
    created_at: Mapped[str] = mapped_column(String(10), default="")
    updated_at: Mapped[str] = mapped_column(String(10), default="")


class ReviewRecordORM(Base):
    """复习记录（第 54 节）。

    注意：本表是历史统计（可丢失），掌握度以知识 frontmatter 的 mastery 块为准，
    重建索引后 master 数据不丢失（PROJECT_PLAN.md 第 56/68 节）。
    """

    __tablename__ = "review_record"

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_id: Mapped[str] = mapped_column(String(160), index=True)  # 知识 slug
    review_date: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    result: Mapped[str] = mapped_column(String(16), default="correct")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    duration: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(String(19), default="")
