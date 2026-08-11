"""Markdown 采集器：Markdown 更新/新增时产生事件（第 24 节 markdown_update）。"""

from __future__ import annotations

from app.collector.base import InboxStore
from app.core.enums import EventSource, EventType
from app.models.event import KnowledgeEvent, now_iso


def markdown_update_event(rel_path: str, session_id: str = "") -> KnowledgeEvent:
    """Markdown 文件变化事件。"""
    return KnowledgeEvent(
        source=EventSource.MARKDOWN,
        event_type=EventType.MARKDOWN_UPDATE,
        session_id=session_id,
        timestamp=now_iso(),
        content="",
        metadata={"file": rel_path},
    )


def import_material_event(file_path: str, note: str = "") -> KnowledgeEvent:
    """资料导入事件（manual_import）。"""
    return KnowledgeEvent(
        source=EventSource.MANUAL,
        event_type=EventType.MANUAL_IMPORT,
        timestamp=now_iso(),
        content=note,
        metadata={"file": file_path},
    )


def write_markdown_update(rel_path: str, settings=None) -> str:
    """写入 markdown_update 事件，返回 event_id。"""
    event = markdown_update_event(rel_path)
    return InboxStore(settings).write(event).stem
