"""采集器（PROJECT_PLAN.md 第 22-25 节）。

Hook 只负责：监听 → 采集 → 写入 Event（sources/inbox/*.json）。
不负责 LLM 分析、数据库写入、知识分类（第 23/48 节）。
"""

from __future__ import annotations

from app.collector.base import payload_to_event, write_event  # noqa: F401
