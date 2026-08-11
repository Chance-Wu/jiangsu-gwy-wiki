"""事件模型（PROJECT_PLAN.md 第 22/25 节）。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.core.enums import EventSource, EventStatus, EventType


def now_iso() -> str:
    """本地时间的 ISO 字符串（毫秒级，供事件时间戳使用）。"""
    return datetime.now().isoformat(timespec="seconds")


class KnowledgeEvent(BaseModel):
    """统一事件格式。Hook / 手动导入均写入此模型，落盘到 sources/inbox/。"""

    event_id: str = ""
    source: EventSource = EventSource.MANUAL
    event_type: EventType = EventType.MANUAL_IMPORT
    session_id: str = ""
    timestamp: str = Field(default_factory=now_iso)
    content: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    status: EventStatus = EventStatus.PENDING
