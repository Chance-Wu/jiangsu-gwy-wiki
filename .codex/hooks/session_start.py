#!/usr/bin/env python3
"""Codex SessionStart Hook：捕获会话开始事件（第 23/25 节）。

只做采集，不分析；任何异常都保证 exit 0，不拖慢 Codex。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".codex" / "hooks"))

import event_writer  # noqa: E402

if __name__ == "__main__":
    event_writer.main(source="codex")
