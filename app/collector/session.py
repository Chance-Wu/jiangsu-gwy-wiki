"""会话事件采集（第 25 节 session_start / prompt_submit / session_end）。"""

from __future__ import annotations

from app.collector.base import InboxStore
from app.core.enums import EventSource, EventType
from app.models.event import KnowledgeEvent, now_iso


def session_event(
    event_type: EventType,
    content: str = "",
    session_id: str = "",
    source: EventSource = EventSource.CODEX,
    metadata: dict | None = None,
) -> KnowledgeEvent:
    """构造一个会话事件。"""
    return KnowledgeEvent(
        source=source,
        event_type=event_type,
        session_id=session_id,
        timestamp=now_iso(),
        content=content,
        metadata=metadata or {},
    )


def write_session_event(
    event_type: EventType,
    content: str = "",
    session_id: str = "",
    source: EventSource = EventSource.CODEX,
    settings=None,
) -> str:
    """写入会话事件，返回 event_id。"""
    event = session_event(event_type, content, session_id, source)
    return InboxStore(settings).write(event).stem
