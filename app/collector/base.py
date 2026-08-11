"""采集器公共逻辑：payload → KnowledgeEvent → Inbox 文件。"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings
from app.core.enums import EventSource, EventStatus, EventType
from app.models.event import KnowledgeEvent, now_iso

logger = logging.getLogger("gwyiki.collector")


class InboxStore:
    """sources/inbox/ 目录的读写（第 22 节）。

    文件名格式：YYYYMMDD-NNN.json；文件内容为 KnowledgeEvent（第 25 节）。
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.dir = self.settings.abs_path(self.settings.inbox_dir)

    # ---------- 写 ----------

    def next_event_id(self) -> str:
        """生成 YYYYMMDD-NNN 事件 ID。"""
        today = datetime.now().strftime("%Y%m%d")
        prefix = f"{today}-"
        count = 1
        if self.dir.exists():
            existing = [p.stem for p in self.dir.glob(f"{prefix}*.json")]
            for stem in existing:
                try:
                    count = max(count, int(stem.split("-")[-1]) + 1)
                except ValueError:
                    continue
        return f"{prefix}{count:03d}"

    def write(self, event: KnowledgeEvent) -> Path:
        """把事件写入 inbox。"""
        self.dir.mkdir(parents=True, exist_ok=True)
        if not event.event_id:
            event.event_id = self.next_event_id()
        path = self.dir / f"{event.event_id}.json"
        payload = event.model_dump(mode="json")
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("event written: %s (%s/%s)", event.event_id, event.source.value, event.event_type.value)
        return path

    # ---------- 读 ----------

    def list(self, status: EventStatus | None = None) -> list[tuple[Path, KnowledgeEvent]]:
        """列出 inbox 事件（按文件名排序），可过滤状态。"""
        if not self.dir.exists():
            return []
        result: list[tuple[Path, KnowledgeEvent]] = []
        for path in sorted(self.dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                event = KnowledgeEvent.model_validate(data)
            except (json.JSONDecodeError, ValueError) as exc:
                logger.warning("inbox 文件损坏，跳过 %s: %s", path.name, exc)
                continue
            if status is None or event.status == status:
                result.append((path, event))
        return result

    def pending(self) -> list[tuple[Path, KnowledgeEvent]]:
        return self.list(EventStatus.PENDING)

    def update_status(self, event: KnowledgeEvent, status: EventStatus) -> Path:
        """更新事件状态并重写文件。"""
        event.status = status
        path = self.dir / f"{event.event_id}.json"
        path.write_text(
            json.dumps(event.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path


# ---------- Hook payload 转换（第 23/24/25 节） ----------

_EVENT_NAME_MAP: dict[str, EventType] = {
    "session_start": EventType.SESSION_START,
    "sessionstart": EventType.SESSION_START,
    "prompt_submit": EventType.PROMPT_SUBMIT,
    "promptsubmission": EventType.PROMPT_SUBMIT,
    "userpromptsubmit": EventType.PROMPT_SUBMIT,
    "stop": EventType.SESSION_END,
    "session_end": EventType.SESSION_END,
    "sessionend": EventType.SESSION_END,
}


def payload_to_event(payload: dict[str, Any], source: EventSource) -> KnowledgeEvent | None:
    """把 Codex / ZCode Hook 的 payload 转成 KnowledgeEvent。

    Hook 输入格式（JSON，stdin）：{hook_event_name, session_id, timestamp, prompt/content, ...}
    各家实现字段略有差异，这里做防御性解析。
    """
    if not payload:
        return None
    raw_name = str(
        payload.get("hook_event_name")
        or payload.get("event_name")
        or payload.get("event")
        or ""
    ).lower()
    event_type = _EVENT_NAME_MAP.get(raw_name)
    if event_type is None:
        logger.warning("未知 hook 事件名: %r，忽略", raw_name)
        return None

    content = (
        payload.get("prompt")
        or payload.get("content")
        or payload.get("message")
        or payload.get("text")
        or payload.get("output")
        or payload.get("response")
        or payload.get("preview")
        or payload.get("completion")
        or ""
    )
    if isinstance(content, (dict, list)):
        content = json.dumps(content, ensure_ascii=False)
    content = str(content or "")

    session_id = str(
        payload.get("session_id")
        or payload.get("sessionId")
        or payload.get("conversation_id")
        or ""
    )
    timestamp = str(payload.get("timestamp") or now_iso())

    return KnowledgeEvent(
        source=source,
        event_type=event_type,
        session_id=session_id,
        timestamp=timestamp,
        content=content,
        status=EventStatus.PENDING,
        metadata={k: v for k, v in payload.items() if k not in ("prompt", "content", "message", "text")},
    )


def write_event(event: KnowledgeEvent, settings: Settings | None = None) -> Path:
    """便捷写入（Hook 脚本使用）。"""
    return InboxStore(settings).write(event)
