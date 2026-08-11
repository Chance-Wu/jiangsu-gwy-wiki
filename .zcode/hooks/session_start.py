#!/usr/bin/env python3
"""ZCode SessionStart Hook：会话开始事件采集（第 24 节）。

与 Codex 采用相同事件格式：ZCode → Hook → KnowledgeEvent → Inbox。
只采集，不分析；异常一律 exit 0。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".codex" / "hooks"))

import event_writer  # noqa: E402

if __name__ == "__main__":
    event_writer.main(source="zcode")
