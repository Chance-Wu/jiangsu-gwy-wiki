#!/usr/bin/env python3
"""Codex Stop Hook：会话结束时捕获本次对话（第 72 节闭环起点）。

优先从 transcript 文件读取对话内容（最后 60 行，截取 4000 字符）。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".codex" / "hooks"))

import event_writer  # noqa: E402

_MAX_CHARS = 4000
_TAIL_LINES = 60


def _dig_text(data: dict) -> str:
    """从 Codex transcript 行中尽力还原文本（兼容嵌套 payload.content[].text）。"""
    payload = data.get("payload")
    if isinstance(payload, dict):
        for item in payload.get("content") or []:
            if isinstance(item, dict) and item.get("text"):
                return str(item["text"])
        if isinstance(payload.get("text"), str):
            return payload["text"]
    for key in ("text", "content", "message", "completion"):
        value = data.get(key)
        if value:
            return str(value)
    return ""


def _extract_transcript(transcript_path: str) -> str:
    """从 Codex JSONL transcript 提取文本（best-effort）。"""
    try:
        lines = Path(transcript_path).read_text(encoding="utf-8", errors="ignore").splitlines()[-_TAIL_LINES:]
    except OSError:
        return ""
    texts: list[str] = []
    for line in lines:
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        text = _dig_text(data)
        if text:
            texts.append(text)
    return "\n".join(texts)[-_MAX_CHARS:]


def main() -> None:
    payload = event_writer.read_payload()
    transcript = str(payload.get("transcript_path") or payload.get("transcriptPath") or "")
    if transcript:
        content = _extract_transcript(transcript)
        if content:
            payload["content"] = content
    event_writer.write_event(payload, source="codex")
    sys.exit(0)


if __name__ == "__main__":
    main()
