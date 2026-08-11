"""事件采集测试（第 22/23/24/25 节）。"""

from __future__ import annotations

from app.collector.base import InboxStore, payload_to_event
from app.collector.codex import codex_event
from app.collector.zcode import zcode_event
from app.core.enums import EventSource, EventStatus, EventType
from app.models.event import KnowledgeEvent


def test_payload_to_event_mapping():
    payload = {
        "hook_event_name": "PromptSubmission",
        "session_id": "s1",
        "prompt": "什么是增长率？",
        "timestamp": "2026-08-11T21:00:00",
    }
    event = payload_to_event(payload, EventSource.CODEX)
    assert event is not None
    assert event.source == EventSource.CODEX
    assert event.event_type == EventType.PROMPT_SUBMIT
    assert event.session_id == "s1"
    assert event.content == "什么是增长率？"
    assert event.status == EventStatus.PENDING


def test_codex_stop_event():
    event = codex_event({"hook_event_name": "Stop", "session_id": "s2", "content": "回答内容"})
    assert event is not None
    assert event.event_type == EventType.SESSION_END
    assert event.content == "回答内容"


def test_zcode_event():
    event = zcode_event({"hook_event_name": "UserPromptSubmit", "session_id": "z1", "prompt": "申论怎么写？"})
    assert event is not None
    assert event.source == EventSource.ZCODE
    assert event.event_type == EventType.PROMPT_SUBMIT


def test_unknown_event_ignored():
    assert payload_to_event({"hook_event_name": "UnknownThing"}, EventSource.CODEX) is None
    assert payload_to_event({}, EventSource.CODEX) is None


def test_inbox_write_read_update(settings):
    store = InboxStore(settings)
    event = KnowledgeEvent(source=EventSource.MANUAL, event_type=EventType.MANUAL_IMPORT, content="测试内容")
    path = store.write(event)
    assert path.name.endswith(".json")
    assert path.stem == event.event_id

    items = store.list()
    assert len(items) == 1
    assert items[0][1].content == "测试内容"

    store.update_status(event, EventStatus.PROCESSED)
    items = store.list(EventStatus.PROCESSED)
    assert len(items) == 1
    assert items[0][1].status == EventStatus.PROCESSED
    assert store.pending() == []
