#!/usr/bin/env python3
"""ZCode Stop Hook：会话结束时捕获对话（第 24/72 节）。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".codex" / "hooks"))

import event_writer  # noqa: E402

if __name__ == "__main__":
    event_writer.main(source="zcode")
