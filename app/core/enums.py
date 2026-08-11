"""领域枚举定义（PROJECT_PLAN.md 第 14/15/17/20/25/64 节）。"""

from __future__ import annotations

from enum import Enum


class KnowledgeType(str, Enum):
    """知识类型（第 14 节）。"""

    CONCEPT = "concept"
    FORMULA = "formula"
    METHOD = "method"
    RULE = "rule"
    THEORY = "theory"
    FACT = "fact"
    LAW = "law"
    POLICY = "policy"
    EXAMPLE = "example"
    TRICK = "trick"
    MISTAKE = "mistake"
    SUMMARY = "summary"


class KnowledgeStatus(str, Enum):
    """知识状态生命周期（第 15 节）。"""

    CAPTURED = "captured"
    CANDIDATE = "candidate"
    REVIEWING = "reviewing"
    PUBLISHED = "published"
    VERIFIED = "verified"
    DEPRECATED = "deprecated"


class RelationType(str, Enum):
    """知识关系类型（第 17 节）。"""

    RELATED = "related"
    PREREQUISITE = "prerequisite"
    SUCCESSOR = "successor"
    SIMILAR = "similar"
    CONTRAST = "contrast"
    BELONGS_TO = "belongs_to"
    TESTED_BY = "tested_by"
    DERIVED_FROM = "derived_from"
    CAUSED_BY = "caused_by"


class EventType(str, Enum):
    """事件类型（第 25 节）。"""

    SESSION_START = "session_start"
    PROMPT_SUBMIT = "prompt_submit"
    SESSION_END = "session_end"
    MANUAL_IMPORT = "manual_import"
    MARKDOWN_UPDATE = "markdown_update"
    QUESTION_CREATED = "question_created"
    MISTAKE_CREATED = "mistake_created"


class EventSource(str, Enum):
    """事件来源（第 24/25 节）。"""

    CODEX = "codex"
    ZCODE = "zcode"
    MANUAL = "manual"
    MARKDOWN = "markdown"
    CLI = "cli"


class EventStatus(str, Enum):
    """事件处理状态。"""

    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class QuestionType(str, Enum):
    """题型（第 19 节）。"""

    SINGLE = "single"  # 单选题
    MULTIPLE = "multiple"  # 多选题
    JUDGEMENT = "judgement"  # 判断题
    FILL = "fill"  # 填空题
    ESSAY = "essay"  # 主观题（申论）
    COMPREHENSIVE = "comprehensive"  # 综合题


class MistakeType(str, Enum):
    """错误类型（第 20 节）。"""

    CONCEPT_ERROR = "concept_error"
    FORMULA_ERROR = "formula_error"
    CALCULATION_ERROR = "calculation_error"
    READING_ERROR = "reading_error"
    LOGIC_ERROR = "logic_error"
    CARELESS = "careless"
    TIME_MANAGEMENT = "time_management"
    UNKNOWN = "unknown"


class ReviewResult(str, Enum):
    """复习结果。"""

    CORRECT = "correct"
    WRONG = "wrong"


class Permission(str, Enum):
    """AI 操作权限（第 64 节）。"""

    READ = "READ"
    WRITE_CANDIDATE = "WRITE_CANDIDATE"
    WRITE_KNOWLEDGE = "WRITE_KNOWLEDGE"
    UPDATE_RELATION = "UPDATE_RELATION"
    DELETE = "DELETE"
    ADMIN = "ADMIN"

    @classmethod
    def default_agent(cls) -> set["Permission"]:
        """默认 Agent 权限：只读 + 写候选 + 更新关系。"""
        return {
            cls.READ,
            cls.WRITE_CANDIDATE,
            cls.UPDATE_RELATION,
        }
