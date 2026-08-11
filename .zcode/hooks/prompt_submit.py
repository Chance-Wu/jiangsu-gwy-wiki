#!/usr/bin/env python3
"""ZCode UserPromptSubmit Hook：用户提问事件采集（第 24 节）。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".codex" / "hooks"))

import event_writer  # noqa: E402

if __name__ == "__main__":
    event_writer.main(source="zcode")
