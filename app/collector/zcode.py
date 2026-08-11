"""ZCode Hook 采集器（PROJECT_PLAN.md 第 24 节）。

与 Codex 采用相同事件格式：ZCode → Hook → KnowledgeEvent → Inbox。
"""

from __future__ import annotations

from typing import Any

from app.collector.base import payload_to_event
from app.core.enums import EventSource
from app.models.event import KnowledgeEvent


def zcode_event(payload: dict[str, Any]) -> KnowledgeEvent | None:
    """ZCode hook payload → KnowledgeEvent（source=zcode）。"""
    return payload_to_event(payload, EventSource.ZCODE)
