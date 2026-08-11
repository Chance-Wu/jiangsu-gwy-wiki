"""Codex Hook 采集器（PROJECT_PLAN.md 第 23 节）。

Codex Hook 只负责监听与采集，把对话事件写入 sources/inbox/。
"""

from __future__ import annotations

from typing import Any

from app.collector.base import payload_to_event
from app.core.enums import EventSource
from app.models.event import KnowledgeEvent


def codex_event(payload: dict[str, Any]) -> KnowledgeEvent | None:
    """Codex hook payload → KnowledgeEvent（source=codex）。"""
    return payload_to_event(payload, EventSource.CODEX)
